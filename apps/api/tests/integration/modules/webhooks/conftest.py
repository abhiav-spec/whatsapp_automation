"""Meta's side: signed webhooks. And our background program, run on what was saved."""

import asyncio
import hashlib
import hmac
import json

import httpx
import pytest
from fake_meta.server import APP_SECRET, PHONE_NUMBER_ID

from modules.webhooks.events.webhook_task_handler import webhook_task_handler
from shared.database.engine import create_engine
from shared.database.session import create_session_factory

PATH = "/webhooks/whatsapp"


@pytest.fixture
def post(address, db, meta):
    """Send raw bytes, with a good signature unless another one is given."""

    def run(body: bytes, signature: str | None = "good") -> httpx.Response:
        if signature == "good":
            signature = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
        headers = {"X-Hub-Signature-256": signature} if signature else {}
        return httpx.post(address + PATH, content=body, headers=headers)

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
            handle = webhook_task_handler(create_session_factory(engine), app.state.settings)
            try:
                if at_once:
                    await asyncio.gather(*(handle(str(event)) for event in waiting))
                else:
                    for event in waiting:
                        await handle(str(event))
            finally:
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
