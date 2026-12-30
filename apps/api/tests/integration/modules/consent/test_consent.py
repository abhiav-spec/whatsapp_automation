from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from factories import error_code, wait_for_locks

FORM = {"source": "billing_form", "proof_note": "Bill 1042"}
CALL = {"source": "phone_call"}


def ago(**time) -> str:
    return (datetime.now(UTC) - timedelta(**time)).isoformat()


@pytest.fixture
def contact(add_contact):
    return f"/contacts/{add_contact(name='Asha')['id']}"


def events(db):
    return db.rows("select action::text, source, proof_note, user_id from consent_events order by id")


def test_consent_is_saved_with_its_proof(db, staff, contact):
    when = ago(days=2)
    answer = staff.post(f"{contact}/consent", {**FORM, "occurred_at": when})
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert (body["consent_status"], body["opted_out_at"]) == ("granted", None)
    assert datetime.fromisoformat(body["consented_at"]) == datetime.fromisoformat(when)
    assert events(db) == [("granted", "billing_form", "Bill 1042", staff.user.id)]
    history = staff.get(contact).json()["consent_history"]
    assert history[0]["recorded_by"] == "Test User"


def test_without_a_date_the_time_is_now(staff, contact):
    body = staff.post(f"{contact}/consent", FORM).json()
    assert abs(datetime.now(UTC) - datetime.fromisoformat(body["consented_at"])) < timedelta(minutes=1)


def test_stop_ends_consent_and_staff_cannot_bring_it_back(db, staff, contact):
    staff.post(f"{contact}/consent", FORM)
    assert staff.post(f"{contact}/opt-out", CALL).json()["consent_status"] == "opted_out"
    answer = staff.post(f"{contact}/consent", FORM)
    assert (answer.status_code, error_code(answer)) == (422, "opted_out")
    assert staff.get(contact).json()["consent_status"] == "opted_out"
    assert [event[0] for event in events(db)] == ["granted", "opted_out"]


def test_stop_works_without_an_earlier_consent(staff, contact):
    assert staff.post(f"{contact}/opt-out", CALL).json()["consent_status"] == "opted_out"


def test_a_second_stop_is_fine_and_keeps_the_first_date(db, staff, contact):
    first = staff.post(f"{contact}/opt-out", {**CALL, "occurred_at": ago(days=3)}).json()
    second = staff.post(f"{contact}/opt-out", CALL)
    assert (second.status_code, second.json()) == (200, first)
    assert len(events(db)) == 1


def test_an_admin_undoes_a_stop_with_a_reason(db, admin, staff, contact):
    staff.post(f"{contact}/opt-out", CALL)
    body = {"source": "shop_visit", "proof_note": "Asked for offers again"}
    answer = admin.post(f"{contact}/reverse-opt-out", body)
    assert (answer.json()["consent_status"], answer.json()["opted_out_at"]) == ("granted", None)
    assert events(db)[-1] == ("restored", "shop_visit", "Asked for offers again", admin.user.id)


def test_an_old_form_does_not_cancel_a_newer_stop(db, admin, staff, contact):
    staff.post(f"{contact}/opt-out", {**CALL, "occurred_at": ago(days=2)})
    answer = admin.post(f"{contact}/reverse-opt-out", {**FORM, "occurred_at": ago(days=3)})
    assert error_code(answer) == "consent_too_old"
    assert staff.get(contact).json()["consent_status"] == "opted_out"
    assert admin.post(f"{contact}/reverse-opt-out", {**FORM, "occurred_at": ago(days=1)}).status_code == 200


def test_only_a_stop_can_be_undone(admin, staff, contact):
    assert error_code(admin.post(f"{contact}/reverse-opt-out", FORM)) == "not_opted_out"
    staff.post(f"{contact}/consent", FORM)
    assert error_code(admin.post(f"{contact}/reverse-opt-out", FORM)) == "not_opted_out"


def test_undoing_needs_a_reason(admin, staff, contact):
    staff.post(f"{contact}/opt-out", CALL)
    for note in ({}, {"proof_note": None}, {"proof_note": "  "}):
        assert admin.post(f"{contact}/reverse-opt-out", {"source": "website", **note}).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"source": None},
        {"source": "friend"},
        {"source": "whatsapp_reply"},  # only the system may write this one
        {"source": "other", "proof_note": None},
        {"proof_note": "x" * 501},
        {"proof_note": "a\x00"},
        {"occurred_at": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
        {"occurred_at": "1999-12-31T00:00:00Z"},
        {"occurred_at": "0001-01-01T00:00:00+14:00"},
        {"occurred_at": "2026-12-29T10:00:00"},  # no time zone
        {"occurred_at": "yesterday"},
        {"action": "granted"},
    ],
)
def test_wrong_input_records_nothing(db, staff, contact, change):
    for path in ("consent", "opt-out"):
        assert staff.post(f"{contact}/{path}", {**FORM, **change}).status_code == 422
    assert events(db) == []


def test_a_note_may_have_more_than_one_line(db, staff, contact):
    staff.post(f"{contact}/consent", {"source": "other", "proof_note": "Trade fair\nStand 12"})
    assert events(db)[0][2] == "Trade fair\nStand 12"


def test_the_audit_log_has_the_source_but_not_the_note(db, admin, staff, contact):
    staff.post(f"{contact}/consent", FORM)
    staff.post(f"{contact}/opt-out", CALL)
    admin.post(f"{contact}/reverse-opt-out", FORM)
    query = (
        "select user_id, action, record_id, details from audit_logs"
        " where action like 'consent.%%' order by id"
    )
    contact_id = contact.split("/")[-1]
    assert db.rows(query) == [
        (staff.user.id, "consent.granted", contact_id, {"source": "billing_form"}),
        (staff.user.id, "consent.opted_out", contact_id, {"source": "phone_call"}),
        (admin.user.id, "consent.restored", contact_id, {"source": "billing_form"}),
    ]


def test_an_erased_customer_cannot_get_consent(admin, staff, contact):
    admin.http.delete(contact, headers={"X-CSRF-Token": admin.csrf})
    assert staff.post(f"{contact}/consent", FORM).status_code == 404


def test_stop_cancels_waiting_messages_of_this_customer_only(db, staff, add_contact):
    ids = [add_contact()["id"] for _ in range(2)]
    for contact_id in ids:
        staff.post(f"/contacts/{contact_id}/consent", FORM)
    template = db.one(
        "insert into templates (meta_template_id, name, language, category, status, body)"
        " values ('1', 'offer', 'en', 'MARKETING', 'APPROVED', 'Hi') returning id"
    )
    campaign = db.one(
        "insert into campaigns (name, template_id, created_by, status, confirmed_at, body_snapshot,"
        " requires_approval) values ('C', %s, %s, 'sending', now(), 'Hi', false) returning id",
        template,
        staff.user.id,
    )
    for contact_id in ids:
        db.rows("insert into messages (campaign_id, contact_id) values (%s, %s)", campaign, contact_id)
    staff.post(f"/contacts/{ids[0]}/opt-out", CALL)
    states = dict(db.rows("select contact_id::text, status::text from messages"))
    assert states == {ids[0]: "skipped", ids[1]: "queued"}


def test_stop_wins_when_consent_arrives_at_the_same_moment(db, database_url, staff, contact):
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(2) as pool:
        holder.execute("select 1 from contacts for update")
        stop = pool.submit(staff.post, f"{contact}/opt-out", CALL)
        wait_for_locks(db, 1)
        agree = pool.submit(staff.post, f"{contact}/consent", FORM)
        wait_for_locks(db, 2)
        holder.rollback()
        assert (stop.result().status_code, agree.result().status_code) == (200, 422)
    assert staff.get(contact).json()["consent_status"] == "opted_out"
