"""Made-up templates, customers and campaigns, for several modules."""

import asyncio
import json
import os
from urllib.parse import urlsplit
from uuid import UUID

import pytest
from factories import BODY, VARIABLES

from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.queue.connection import TaskQueue
from shared.queue.topology import EVENTS, FAILED, SEND

CONSENT = {"source": "website"}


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
