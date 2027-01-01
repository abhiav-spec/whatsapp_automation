"""Delivered, read and failed, in any order and any number of times."""

from itertools import permutations

import pytest

TIMES = {"sent": "1767225600", "delivered": "1767225660", "read": "1767225720"}


def status(name, wamid="wamid.9876543210", **more):
    return {"id": wamid, "status": name, "timestamp": TIMES.get(name, "1767225600"), **more}


def message(db, columns="status"):
    [row] = db.rows(f"select {columns} from messages")  # noqa: S608
    return row if len(row) > 1 else row[0]


SECONDS = ", ".join(f"extract(epoch from {name}_at)::bigint::text" for name in TIMES)


@pytest.mark.parametrize("order", list(permutations(TIMES)))
def test_the_order_does_not_matter(sent, news, db, order):
    sent()
    for name in order:
        news(statuses=[status(name)])
    assert message(db) == "read"
    sent_at, delivered_at, read_at = message(db, SECONDS)
    assert (sent_at, read_at) == (TIMES["sent"], TIMES["read"])
    # When "read" comes first, its time stands for "delivered" too.
    first = "delivered" if order.index("delivered") < order.index("read") else "read"
    assert delivered_at == TIMES[first]


def test_statuses_at_the_same_moment(sent, deliver, process, db):
    sent()
    deliver(statuses=[status(name) for name in TIMES])
    process(at_once=True)
    assert message(db) == "read"


def test_a_status_never_goes_back(sent, news, staff, db):
    sent()
    news(statuses=[status("delivered")])
    news(statuses=[status("sent")])
    assert message(db) == "delivered"
    campaign = str(message(db, "campaign_id"))
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"delivered": 1}


@pytest.mark.parametrize("before", ["sending", "unknown"])
def test_our_own_id_corrects_an_unclear_message(sent, news, db, before):
    message_id = sent(status=before)
    news(statuses=[status("delivered", wamid="wamid.new", biz_opaque_callback_data=message_id)])
    assert message(db, "status, wamid") == ("delivered", "wamid.new")


def test_a_message_that_was_sent_after_all_does_not_go_out_again(sent, news, db):
    message_id = sent(status="sending")
    db.rows("update messages set status = 'queued'")
    news(statuses=[status("sent", biz_opaque_callback_data=message_id)])
    assert message(db, "status, skip_reason") == ("skipped", "already_sent")


@pytest.mark.parametrize("before", ["accepted", "sent", "unknown"])
def test_a_later_failure(sent, news, db, before):
    message_id = sent()
    if before != "accepted":
        db.rows("alter table messages disable trigger messages_guard")
        db.rows("update messages set status = %s", before)
        db.rows("alter table messages enable trigger messages_guard")
    failed = status("failed", errors=[{"code": 131049}], biz_opaque_callback_data=message_id)
    news(statuses=[failed])
    assert message(db, "status, error_code, failed_at is not null") == ("failed", 131049, True)
    assert db.one("select status from campaigns") == "sending"
    news(statuses=[status("delivered")])
    assert message(db) == "failed"


def test_a_failure_after_delivery_changes_nothing(sent, news, db):
    sent()
    news(statuses=[status("delivered")])
    news(statuses=[status("failed", errors=[{"code": 131042}])])
    assert message(db, "status, error_code") == ("delivered", None)
    assert db.one("select count(*) from alerts") == 0


def test_a_payment_problem_stops_everything(sent, news, db):
    sent()
    news(statuses=[status("failed", errors=[{"code": 131042}])])
    assert db.rows("select sending_paused, pause_reason from whatsapp_account") == [(True, "payment_problem")]
    assert db.one("select alert_key from alerts") == "payment_problem"


@pytest.mark.parametrize(("code", "reason"), [(132015, "template_problem"), (999999, "unknown_error")])
def test_a_failure_that_pauses_the_campaign(sent, news, db, code, reason):
    sent()
    news(statuses=[status("failed", errors=[{"code": code}])])
    assert db.rows("select status, pause_reason from campaigns") == [("paused", reason)]


def test_meta_says_that_the_customer_stopped(sent, news, db):
    sent()
    news(statuses=[status("failed", errors=[{"code": 131050}])])
    assert db.one("select consent_status from contacts") == "opted_out"
    assert db.one("select source from consent_events where action = 'opted_out'") == "whatsapp"


def test_news_that_is_not_for_us(sent, news, db):
    sent()
    other = "0191a5a0-0000-7000-8000-000000000001"
    strange = [
        status("read", wamid="wamid.x"),
        status("read", wamid="wamid.y", biz_opaque_callback_data=other),
    ]
    news(statuses=[*strange, status("played"), {"id": "w"}])
    assert message(db) == "accepted"
    assert db.one("select count(*) from webhook_events where processed_at is null") == 0


def test_the_user_id_is_remembered(sent, news, db):
    sent()
    news(statuses=[status("sent", recipient_user_id="IN.1")])
    assert db.one("select whatsapp_user_id from contacts") == "IN.1"
    sent(phone="9876543211")
    news(statuses=[status("sent", wamid="wamid.9876543211", recipient_user_id="IN.1")])
    assert db.rows("select phone from contacts where whatsapp_user_id = 'IN.1'") == [("919876543210",)]


def test_an_erased_customer_leaves_nothing(sent, deliver, process, news, admin, db):
    message_id = sent()
    contact = message(db, "contact_id")
    news(statuses=[status("sent", recipient_id="919876543210")])
    deliver(statuses=[status("delivered", recipient_id="919876543210", biz_opaque_callback_data=message_id)])
    answer = admin.http.delete(f"/contacts/{contact}", headers={"X-CSRF-Token": admin.csrf})
    assert answer.status_code < 300
    process()
    assert message(db, "status, wamid") == ("delivered", None)
    assert db.rows("select payload, contact_id from webhook_events") == [({}, None)]
