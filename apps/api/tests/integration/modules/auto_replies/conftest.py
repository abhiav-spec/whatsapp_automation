"""Rules, and a customer who writes."""

import asyncio
import time
from itertools import count

import pytest

from shared.database.engine import create_engine
from shared.database.session import create_session_factory

PHONE = "919876543210"
OFFER = {"name": "Offer", "action": "reply_interested", "keywords": ["offer"], "reply_text": "20% off"}
PRICE = {"name": "Price", "action": "reply", "keywords": ["price"], "reply_text": "See the list"}
CALL = {"name": "A person", "action": "handover", "keywords": ["call me"], "reply_text": "We will call you"}
MENU = {"name": "Menu", "action": "menu", "reply_text": "OFFER, PRICE or CALL ME?"}


@pytest.fixture
def add_rule(admin):
    def add(rule, **changes) -> dict:
        answer = admin.post("/auto-replies", {**rule, **changes})
        assert answer.status_code == 201, answer.text
        return answer.json()

    return add


@pytest.fixture
def rules(add_rule):
    return {rule["name"]: add_rule(rule) for rule in (OFFER, PRICE, CALL, MENU)}


@pytest.fixture
def customer(add_customer):
    return add_customer(phone=PHONE[2:], name="Asha")


@pytest.fixture
def incoming():
    """A message as Meta describes it."""
    numbers = count(1)

    def make(body, phone=PHONE, ago=0, **more) -> dict:
        item = {"id": f"wamid.in{next(numbers)}", "timestamp": str(int(time.time()) - ago), **more}
        item = {"type": "text", "text": {"body": body}, **item} if body else item
        return {**item, "from": phone} if phone else item

    return make


@pytest.fixture
def write(news, incoming, meta):
    """The customer writes. Return the texts that we sent as an answer."""

    def run(body=None, **details) -> list[str]:
        before = len(meta.sent)
        news(messages=[incoming(body, **details)])
        return [message["text"]["body"] for message in meta.sent[before:]]

    return run


@pytest.fixture
def follow_ups(db):
    return lambda: db.rows("select reason, status::text, assigned_to from follow_ups order by created_at")


@pytest.fixture
def replies(db):
    query = "select body, reply_status::text, reply_error_code from inbound_messages order by created_at"
    return lambda: db.rows(query)


@pytest.fixture
def run_work(app, db):
    """Run a function that needs a database session, and return its result."""

    def run(work):
        async def once():
            engine = create_engine(app.state.settings.sqlalchemy_url)
            try:
                async with create_session_factory(engine)() as session:
                    return await work(session)
            finally:
                await engine.dispose()

        return asyncio.run(once())

    return run
