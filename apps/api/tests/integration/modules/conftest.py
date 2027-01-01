"""Made-up templates, customers and campaigns, for several modules."""

import asyncio
import hashlib
import hmac
import json
import os
from urllib.parse import urlsplit
from uuid import UUID

import httpx
import pytest
from factories import BODY, VARIABLES, save_user
from fake_meta.server import APP_SECRET, PHONE_NUMBER_ID

from modules.webhooks.events.webhook_task_handler import webhook_task_handler
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.queue.connection import TaskQueue
from shared.queue.topology import EVENTS, FAILED, SEND
from shared.whatsapp.client import create_whatsapp_client

CONSENT = {"source": "website"}
WEBHOOK_PATH = "/webhooks/whatsapp"


@pytest.fixture
def other_staff(db, open_browser):
    browser = open_browser("staff")
    browser.user = save_user(db, email="other@example.com")
    browser.login(browser.user.email)
    return browser


@pytest.fixture
def add_template(db):
    def add(name="offer", body=BODY, status="APPROVED") -> str:
        parts = json.dumps([{"type": "BODY", "text": body}, {"type": "FOOTER", "text": "Reply STOP"}])
        query = (
            "insert into templates (meta_template_id, name, language, category, status, body, components)"
            " values (%s, %s, 'en', 'MARKETING', %s, %s, %s) returning id"
        )
        return str(db.one(query, name, name, status, body, parts))

    return add


@pytest.fixture
def add_customer(staff, add_contact):
    """A customer with consent."""

    def add(consent=True, **details) -> str:
        contact = add_contact(**details)["id"]
        if consent:
            assert staff.post(f"/contacts/{contact}/consent", CONSENT).status_code == 200
        return contact

    return add


@pytest.fixture
def add_campaign(staff, add_template):
    """A complete draft for all customers."""
    templates = []

    def add(browser=staff, **details) -> str:
        if "template_id" not in details and not templates:
            templates.append(add_template())
        body = {
            "name": "Diwali",
            "template_id": templates[0] if templates else None,
            "variables": VARIABLES,
            "audience": {"all_customers": True},
            **details,
        }
        answer = browser.post("/campaigns", body)
        assert answer.status_code == 201, answer.text
        return answer.json()["id"]

    return add


@pytest.fixture
def act(staff):
    """POST /campaigns/{id}/{action}, which must work. Return the new status."""

    def run(campaign, action, body=None, browser=staff) -> str:
        answer = browser.post(
            f"/campaigns/{campaign}/{action}", body or ({} if action == "confirm" else None)
        )
        assert answer.status_code == 200, answer.text
        return answer.json()["status"]

    return run


@pytest.fixture
def run_job(app, db):
    def run(job) -> None:
        async def once():
            engine = create_engine(app.state.settings.sqlalchemy_url)
            try:
                await job(create_session_factory(engine), None)
            finally:
                await engine.dispose()

        asyncio.run(once())

    return run


@pytest.fixture
def move(db):
    """Give messages a later status, as the sender will do."""

    def to(campaign, *statuses, contact=None) -> None:
        for status in statuses:
            rule = "campaign_id = %s and (%s::uuid is null or contact_id = %s)"
            db.rows(f"update messages set status = %s where {rule}", status, UUID(campaign), contact, contact)  # noqa: S608

    return to


@pytest.fixture(scope="session")
def rabbitmq_url() -> str:
    url = os.environ.get("TEST_RABBITMQ_URL", "")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("TEST_RABBITMQ_URL is missing, so the tests that matter most would not run")
        pytest.skip("TEST_RABBITMQ_URL is not set")
    if not urlsplit(url).path.endswith("_test"):
        pytest.exit("The RabbitMQ virtual host must end in _test, because its tasks are deleted", 1)
    return url


@pytest.fixture
def settings(app, db, meta):
    return app.state.settings


@pytest.fixture
def rabbit(rabbitmq_url, settings):
    """Settings with RabbitMQ, and empty queues."""

    async def empty():
        tasks = TaskQueue(rabbitmq_url)
        async with tasks.channel() as channel:
            for name in (SEND, EVENTS, FAILED):
                await (await channel.get_queue(name)).purge()
        await tasks.close()

    asyncio.run(empty())
    return settings.model_copy(update={"rabbitmq_url": type(settings.jwt_secret)(rabbitmq_url)})


@pytest.fixture
def ready(add_campaign, add_customer, act, db):
    """A confirmed campaign for this many new customers. Return its ID."""

    def make(customers=1) -> str:
        for _ in range(customers):
            add_customer()
        campaign = add_campaign()
        act(campaign, "confirm")
        return campaign

    return make


# Meta's side: signed webhooks. And our background program, run on what was saved.
@pytest.fixture
def post(address, db, meta):
    """Send raw bytes, with a good signature unless another one is given."""

    def run(body: bytes, signature: str | None = "good") -> httpx.Response:
        if signature == "good":
            signature = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
        headers = {"X-Hub-Signature-256": signature} if signature else {}
        return httpx.post(address + WEBHOOK_PATH, content=body, headers=headers)

    return run


@pytest.fixture
def deliver(post):
    """One webhook with these items, for example deliver(statuses=[...])."""

    def run(number=PHONE_NUMBER_ID, **items) -> None:
        value = {"messaging_product": "whatsapp", "metadata": {"phone_number_id": number}, **items}
        body = {"object": "whatsapp_business_account", "entry": [{"id": "1", "changes": [{"value": value}]}]}
        answer = post(json.dumps(body).encode())
        assert (answer.status_code, answer.content) == (200, b"")

    return run


@pytest.fixture
def process(app, db):
    """Handle these saved events, or all that wait. Several at the same time if asked."""

    def run(*ids, at_once=False) -> None:
        waiting = ids or [
            row[0] for row in db.rows("select id from webhook_events where processed_at is null order by id")
        ]

        async def handle_all():
            engine = create_engine(app.state.settings.sqlalchemy_url)
            whatsapp = create_whatsapp_client(app.state.settings)
            handle = webhook_task_handler(create_session_factory(engine), whatsapp, app.state.settings)
            try:
                if at_once:
                    await asyncio.gather(*(handle(str(event)) for event in waiting))
                else:
                    for event in waiting:
                        await handle(str(event))
            finally:
                await whatsapp.close()
                await engine.dispose()

        asyncio.run(handle_all())

    return run


@pytest.fixture
def news(deliver, process):
    def run(**items) -> None:
        deliver(**items)
        process()

    return run


@pytest.fixture
def sent(add_customer, add_campaign, act, move, db):
    """A campaign message that Meta accepted. Return its ID."""

    def make(phone="9876543210", status="accepted") -> str:
        add_customer(phone=phone, name="Asha")
        campaign = add_campaign()
        act(campaign, "confirm")
        move(campaign, "sending")
        if status != "sending":
            move(campaign, status)
        query = (
            "select m.id from messages m join contacts c on c.id = contact_id"
            " where campaign_id = %s and phone = %s"
        )
        message_id = str(db.one(query, campaign, f"91{phone}"))
        if status == "accepted":
            change = "update messages set wamid = %s, accepted_at = now() where id = %s"
            db.rows(change, f"wamid.{phone}", message_id)
        return message_id

    return make
