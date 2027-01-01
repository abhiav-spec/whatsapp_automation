"""The numbers must be right, and staff see only their own."""

import csv
import io
from uuid import UUID, uuid4

import pytest
from factories import error_code


@pytest.fixture
def campaign(add_customer, add_campaign, act, db):
    """A confirmed campaign with one customer for each of these. Return its ID and the customers."""

    def make(*results, browser=None, **details):
        contacts = [add_customer(name=f"Customer {number}") for number in range(len(results))]
        tag = {"browser": browser} if browser else {}
        campaign_id = add_campaign(**tag, **details)
        change = "update campaigns set status = 'sending', body_snapshot = 'x', confirmed_at = now()"
        db.rows(change + " where id = %s", campaign_id)
        for contact, result in zip(contacts, results, strict=True):
            add_message(db, campaign_id, contact, **result)
        return campaign_id, contacts

    return make


PATHS = {
    "sending": ["sending"],
    "accepted": ["sending", "accepted"],
    "sent": ["sending", "sent"],
    "delivered": ["sending", "delivered"],
    "read": ["sending", "read"],
    "failed": ["sending", "failed"],
    "unknown": ["sending", "unknown"],
}


def add_message(db, campaign_id, contact, status="queued", days_ago=0, skip=None, code=None, test=False):
    first = "skipped" if status == "skipped" else "queued"
    query = (
        "insert into messages (campaign_id, contact_id, status, skip_reason, is_test)"
        " values (%s, %s, %s::message_status, %s, %s) returning id"
    )
    message = db.one(query, campaign_id, contact, first, skip, test)
    for step in PATHS.get(status, ()):
        db.rows("update messages set status = %s::message_status where id = %s", step, message)
    db.rows(
        "update messages set error_code = %s, send_started_at = send_started_at - %s * interval '1 day'"
        " where id = %s",
        code,
        days_ago,
        message,
    )


def report(browser, campaign_id) -> dict:
    answer = browser.get(f"/campaigns/{campaign_id}/report")
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_every_number(staff, campaign, add_customer, db):
    everything = [
        {"status": "queued"},
        {"status": "sending"},
        {"status": "accepted"},
        {"status": "sent"},
        {"status": "delivered"},
        {"status": "delivered", "code": 131000},  # an error of an earlier try
        {"status": "read"},
        {"status": "unknown"},
        {"status": "failed", "code": 131026},
        {"status": "failed", "code": 131026},
        {"status": "failed", "code": None},
        {"status": "skipped", "skip": "opted_out"},
        {"status": "skipped", "skip": "opted_out"},
        {"status": "skipped", "skip": "weekly_limit"},
    ]
    campaign_id, contacts = campaign(*everything)
    add_message(db, campaign_id, contacts[0], status="read", test=True)  # never counts
    campaign({"status": "read"})  # another campaign
    db.rows("update campaigns set estimated_cost = 14.26 where id = %s", campaign_id)
    found = report(staff, campaign_id)
    assert found["totals"] == {
        "customers": 14,
        "waiting": 2,
        "sent": 5,
        "delivered": 3,
        "read": 1,
        "failed": 3,
        "skipped": 3,
        "unknown": 1,
    }
    assert found["skipped_because"] == {"opted_out": 2, "weekly_limit": 1}
    assert found["failures"] == [
        {"error_code": 131026, "reason": "It cannot be delivered to this number", "count": 2},
        {"error_code": None, "reason": "Meta gave no reason", "count": 1},
    ]
    assert found["estimated_cost"] == "14.26"
    assert found["cost_of_delivered"] == "3.06"  # 3 x 0.8631 with 18% GST
    assert (found["status"], found["name"]) == ("sending", "Diwali")
    assert found["created_by_name"] == db.one("select name from users where id = %s", staff.user.id)


def test_a_draft(staff, add_campaign):
    found = report(staff, add_campaign())
    assert set(found["totals"].values()) == {0}
    assert (found["skipped_because"], found["failures"]) == ({}, [])
    assert (found["replied"], found["opted_out"], found["cost_of_delivered"]) == (0, 0, "0.00")


def add_reply(db, contact, days_ago=0.0):
    db.rows(
        "insert into inbound_messages (wamid, contact_id, message_type, received_at)"
        " values (%s, %s, 'text', date_trunc('second', now() - %s * interval '1 day'))",
        str(uuid4()),
        contact,
        days_ago,
    )


def add_stop(db, contact, days_ago=0.0):
    db.rows(
        "insert into consent_events (contact_id, action, source, occurred_at)"
        " values (%s, 'opted_out', 'whatsapp_reply', date_trunc('second', now() - %s * interval '1 day'))",
        contact,
        days_ago,
    )


@pytest.mark.parametrize(("add", "field"), [(add_reply, "replied"), (add_stop, "opted_out")])
def test_who_answered(staff, campaign, db, add, field):
    read = {"status": "read", "days_ago": 10}
    first, people = campaign(read, read, read, read, {"status": "failed", "days_ago": 10}, read)
    add(db, people[0], 9)
    if add is add_reply:
        add(db, people[0], 8)  # the same person once more
    add(db, people[1], 11)  # before the campaign
    add(db, people[2], 2.9)  # 7.1 days after it
    add(db, people[3], 4)  # after a later campaign
    db.rows(
        "insert into consent_events (contact_id, action, source, occurred_at)"
        " values (%s, 'granted', 'website', now() - interval '9 days')",  # not a STOP
        people[5],
    )
    add(db, people[4], 9)  # never got the message
    second, _ = campaign()
    add_message_as_granted(db, second, people[3], days_ago=5)
    assert report(staff, first)[field] == 1
    assert report(staff, second)[field] == 1


def add_message_as_granted(db, campaign_id, contact, days_ago):
    """Sent before the customer wrote STOP. The database does not allow that afterwards."""
    db.rows("alter table messages disable trigger messages_guard")
    db.rows(
        "insert into messages (campaign_id, contact_id, status, send_started_at)"
        " values (%s, %s, 'read', now() - %s * interval '1 day')",
        campaign_id,
        contact,
        days_ago,
    )
    db.rows("alter table messages enable trigger messages_guard")


def test_an_answer_in_the_same_second(staff, campaign, db):
    """Meta gives whole seconds, so the answer seems to come before our message."""
    campaign_id, (contact,) = campaign({"status": "read"})
    db.rows("update messages set send_started_at = date_trunc('second', now()) + interval '0.9 seconds'")
    query = (
        "insert into inbound_messages (wamid, contact_id, message_type, received_at)"
        " select 'w', %s, 'text', date_trunc('second', send_started_at) from messages"
    )
    db.rows(query, contact)
    assert report(staff, campaign_id)["replied"] == 1


def read_csv(answer) -> list[list[str]]:
    assert answer.status_code == 200, answer.text
    return list(csv.reader(io.StringIO(answer.content.decode("utf-8-sig"))))


def test_export(staff, admin, campaign, db):
    campaign_id, contacts = campaign(
        {"status": "read", "code": 131000},
        {"status": "failed", "code": 131026},
        {"status": "skipped", "skip": "opted_out"},
        {"status": "read"},
    )
    add_message(db, campaign_id, contacts[0], status="read", test=True)
    change = (
        "update messages set send_started_at = '2027-01-01 03:30+00', delivered_at = '2027-01-01 18:30+00'"
    )
    db.rows(change + " where contact_id = %s and not is_test", contacts[0])
    db.rows("update contacts set name = '=1+1' where id = %s", contacts[1])
    admin.http.delete(f"/contacts/{contacts[3]}", headers={"X-CSRF-Token": admin.csrf}).raise_for_status()
    answer = staff.get(f"/campaigns/{campaign_id}/report/export")
    assert answer.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=" in answer.headers["content-disposition"]
    header, *rows = read_csv(answer)
    assert header == ["name", "phone", "status", "reason", "sent at", "delivered at", "read at"]
    rows = {row[0]: row[1:] for row in rows}
    phones = dict(db.rows("select id::text, phone from contacts"))
    assert rows["Customer 0"] == [phones[contacts[0]], "read", "", "2027-01-01 09:00", "2027-01-02 00:00", ""]
    assert rows["'=1+1"][:3] == [phones[contacts[1]], "failed", "It cannot be delivered to this number"]
    assert rows["Customer 2"] == [phones[contacts[2]], "skipped", "opted_out", "", "", ""]
    assert rows[""][:2] == ["", "read"]  # erased, but the result stays
    assert len(rows) == 4
    log = "select user_id, record_id, details from audit_logs where action = 'campaign.report_exported'"
    assert db.rows(log) == [(staff.user.id, campaign_id, {"count": 4})]


def test_only_the_own_campaigns(staff, other_staff, admin, campaign, open_browser, db):
    campaign_id, _ = campaign({"status": "read"})
    for path in (f"/campaigns/{campaign_id}/report", f"/campaigns/{campaign_id}/report/export"):
        assert admin.get(path).status_code == 200
        hidden = other_staff.get(path)
        assert (hidden.status_code, error_code(hidden)) == (404, "not_found")
        assert open_browser("staff").get(path).status_code == 401
    assert db.one("select count(*) from audit_logs where action = 'campaign.report_exported'") == 1
    assert error_code(staff.get(f"/campaigns/{uuid4()}/report")) == "not_found"


def dashboard(browser, **query) -> dict:
    answer = browser.get("/dashboard", params=query)
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_an_empty_dashboard(staff, admin):
    found = dashboard(staff)
    assert set(found["messages"].values()) == {0}
    assert (found["campaigns"], found["recent_campaigns"]) == ({}, [])
    assert found["customers"] == {"total": 0, "with_consent": 0, "opted_out": 0}
    assert (found["open_follow_ups"], found["sending_paused"], found["open_alerts"]) == (0, False, None)
    assert dashboard(admin)["open_alerts"] == 0


def test_the_dashboard(staff, other_staff, admin, campaign, add_contact, add_campaign, db):
    old = {"status": "read", "days_ago": 40}
    mine, people = campaign({"status": "read"}, {"status": "failed"}, old, {"status": "queued"})
    other, _ = campaign({"status": "sent"}, browser=other_staff, name="Other")
    add_message(db, mine, people[0], status="read", test=True)
    draft = add_campaign(name="Draft")
    add_contact()
    add_stop(db, people[1])
    for contact, user in ((people[0], staff.user.id), (people[1], other_staff.user.id), (people[2], None)):
        db.rows(
            "insert into follow_ups (contact_id, assigned_to, reason) values (%s, %s, 'x')", contact, user
        )
    db.rows(
        "insert into follow_ups (contact_id, assigned_to, reason, status, note, closed_at)"
        " values (%s, %s, 'x', 'closed', 'Called', now())",
        people[3],
        staff.user.id,
    )
    erased = add_contact()["id"]
    admin.http.delete(f"/contacts/{erased}", headers={"X-CSRF-Token": admin.csrf}).raise_for_status()
    db.rows("insert into alerts (alert_key, message) values ('a', 'x'), ('b', 'x')")
    db.rows("update alerts set resolved_at = now() where alert_key = 'b'")

    found = dashboard(staff)
    assert {name: count for name, count in found["messages"].items() if count} == {
        "customers": 2,
        "sent": 1,
        "delivered": 1,
        "read": 1,
        "failed": 1,
    }
    assert dashboard(staff, days=45)["messages"]["read"] == 2
    assert found["campaigns"] == {"draft": 1, "sending": 1}
    assert [recent["id"] for recent in found["recent_campaigns"]] == [draft, mine]
    totals = found["recent_campaigns"][1]["totals"]
    assert (totals["customers"], totals["read"], totals["waiting"]) == (4, 2, 1)
    assert found["customers"] == {"total": 6, "with_consent": 4, "opted_out": 1}
    assert (found["open_follow_ups"], found["open_alerts"]) == (1, None)

    of_other = dashboard(other_staff)
    assert (of_other["messages"]["customers"], of_other["open_follow_ups"]) == (1, 1)
    assert [recent["id"] for recent in of_other["recent_campaigns"]] == [other]

    of_admin = dashboard(admin)
    assert of_admin["messages"]["customers"] == 3
    assert [recent["id"] for recent in of_admin["recent_campaigns"]] == [draft, other, mine]
    assert (of_admin["open_follow_ups"], of_admin["open_alerts"]) == (3, 1)


def test_five_recent_campaigns(staff, add_campaign):
    made = [add_campaign(name=str(number)) for number in range(6)]
    assert [recent["id"] for recent in dashboard(staff)["recent_campaigns"]] == made[:0:-1]


def test_the_dashboard_shows_a_pause(staff, db, settings):
    db.rows(
        "insert into whatsapp_account (phone_number_id, sending_paused, pause_reason, paused_at)"
        " values (%s, true, 'token_expired', now())",
        settings.whatsapp_phone_number_id,
    )
    assert dashboard(staff)["sending_paused"] is True


@pytest.mark.parametrize("days", [0, 91, "x"])
def test_wrong_period(staff, days):
    assert error_code(staff.get("/dashboard", params={"days": days})) == "wrong_input"


def test_without_login(open_browser):
    assert open_browser("admin").get("/dashboard").status_code == 401


def test_from_sending_to_the_report(staff, sent, news, db):
    """The whole way: Meta reports "read", and the customer writes STOP."""
    message = sent()
    campaign_id = db.one("select campaign_id from messages where id = %s", UUID(message))
    status = {"id": "wamid.9876543210", "status": "read", "timestamp": "1767225600"}
    moment = str(db.one("select extract(epoch from send_started_at)::bigint + 1 from messages"))
    stop = {"id": "w", "from": "919876543210", "timestamp": moment, "type": "text", "text": {"body": "STOP"}}
    news(statuses=[status], messages=[stop])
    found = report(staff, campaign_id)
    assert (found["totals"]["read"], found["replied"], found["opted_out"]) == (1, 1, 1)
