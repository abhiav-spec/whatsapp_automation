"""Confirm, approve, pause, resume, cancel, test messages and the two jobs."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from factories import VARIABLES, error_code, wait_for_locks

from modules.campaigns.jobs.complete_campaigns_job import complete_campaigns_job
from modules.campaigns.jobs.start_scheduled_campaigns_job import start_scheduled_campaigns_job


def soon(**time) -> dict:
    return {"scheduled_at": (datetime.now(UTC) + timedelta(**time)).isoformat()}


@pytest.fixture
def change_settings(app, monkeypatch):
    def change(**values):
        changed = app.state.settings.model_copy(update=values)
        monkeypatch.setitem(app.state._state, "settings", changed)

    return change


def test_confirming_queues_one_message_for_each_customer(staff, add_campaign, add_customer, db):
    asha, unnamed = add_customer(name="Asha"), add_customer()
    add_customer(consent=False)
    campaign = add_campaign()
    answer = staff.post(f"/campaigns/{campaign}/confirm", {})
    assert answer.status_code == 200, answer.text
    result = answer.json()
    assert (result["status"], result["estimated_cost"]) == ("sending", "2.04")
    assert result["started_at"] and result["confirmed_at"] and not result["requires_approval"]
    rows = db.rows("select contact_id::text, variables, status, is_test from messages")
    assert sorted(rows) == sorted(
        [
            (asha, {"1": "Asha", "2": "20%"}, "queued", False),
            (unnamed, {"1": "friend", "2": "20%"}, "queued", False),
        ]
    )
    log = db.rows("select details from audit_logs where action = 'campaign.confirmed'")
    assert log == [({"messages": 2, "status": "sending"},)]


def test_later_changes_do_not_reach_a_confirmed_campaign(staff, add_campaign, add_customer, act, db):
    add_customer(name="Asha")
    campaign = add_campaign()
    act(campaign, "confirm")
    add_customer(name="Late")
    db.rows("update templates set body = 'New text'")
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["body"], details["template_name"]) == ("Hi {{1}}, get {{2}} off.", "offer")
    assert details["messages"] == {"queued": 1}
    for answer in (
        staff.patch(f"/campaigns/{campaign}", {"name": "X"}),
        staff.get(f"/campaigns/{campaign}/preview"),
        staff.post(f"/campaigns/{campaign}/confirm", {}),
    ):
        assert error_code(answer) == "wrong_status"


@pytest.mark.parametrize(
    ("draft", "code"),
    [
        ({"variables": {"1": VARIABLES["1"]}}, "missing_variables"),
        ({"audience": {}}, "no_audience"),
        ({}, "no_customers"),
    ],
)
def test_an_unfinished_draft_cannot_be_confirmed(staff, add_campaign, add_customer, db, draft, code):
    add_customer(consent=False)
    campaign = add_campaign(**draft)
    answer = staff.post(f"/campaigns/{campaign}/confirm", {})
    assert (answer.status_code, error_code(answer)) == (422, code)
    assert db.rows("select status, confirmed_at from campaigns") == [("draft", None)]


def test_a_template_can_become_unusable(staff, add_campaign, add_customer, db):
    add_customer()
    campaign = add_campaign()
    db.rows("update templates set status = 'PAUSED'")
    assert error_code(staff.post(f"/campaigns/{campaign}/confirm", {})) == "template_problem"


def test_confirming_twice_at_once_sends_once(staff, add_campaign, add_customer, db, database_url):
    add_customer()
    campaign = add_campaign()
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(3) as pool:
        holder.execute("select 1 from campaigns for update")
        answers = [pool.submit(staff.post, f"/campaigns/{campaign}/confirm", {}) for _ in range(3)]
        wait_for_locks(db, 3)
        holder.rollback()
        assert sorted(answer.result().status_code for answer in answers) == [200, 422, 422]
    assert db.one("select count(*) from messages") == 1


def test_a_stop_during_confirming_wins(staff, add_campaign, add_customer, db, database_url):
    add_customer()
    stopped = add_customer()
    campaign = add_campaign()
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(1) as pool:
        holder.execute(
            "insert into consent_events (contact_id, action, source) values (%s, 'opted_out', 'whatsapp')",
            [stopped],
        )
        answer = pool.submit(staff.post, f"/campaigns/{campaign}/confirm", {})
        wait_for_locks(db, 1)
        holder.commit()
        assert answer.result().status_code == 200, answer.result().text
    assert db.one("select count(*) from messages") == 1
    assert db.one("select count(*) from messages where contact_id = %s", stopped) == 0


def test_a_later_stop_skips_the_message(staff, add_campaign, add_customer, act):
    customer = add_customer()
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm")
    staff.post(f"/contacts/{customer}/opt-out", {"source": "phone_call"})
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"queued": 1, "skipped": 1}


def test_the_weekly_limit(staff, add_campaign, add_customer, act, move, db):
    busy, free = add_customer(), add_customer()
    for _ in range(2):
        campaign = add_campaign()
        act(campaign, "confirm")
        move(campaign, "sending", "accepted", contact=busy)
        move(campaign, "sending", "failed", contact=free)  # a failed message did not reach the customer
    campaign = add_campaign()
    preview = staff.get(f"/campaigns/{campaign}/preview").json()
    assert (preview["eligible"], preview["blocked"]["weekly_limit"]) == (1, 1)
    act(campaign, "confirm")
    query = "select contact_id::text from messages where campaign_id = %s"
    assert db.rows(query, campaign) == [(free,)]
    # A week later the same customer can get one again.
    later = add_campaign()
    act(later, "confirm", soon(days=7, minutes=1))
    assert len(db.rows(query, later)) == 2


def test_the_weekly_limit_can_be_changed(staff, add_campaign, add_customer, act, move, change_settings):
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm")
    move(campaign, "sending", "accepted")
    path = f"/campaigns/{add_campaign()}/preview"
    assert staff.get(path).json()["eligible"] == 1
    change_settings(max_marketing_per_7_days=1)
    assert staff.get(path).json()["eligible"] == 0


def test_a_scheduled_campaign_starts_at_its_time(staff, add_campaign, add_customer, act, run_job, db):
    add_customer()
    campaign = add_campaign()
    assert act(campaign, "confirm", soon(hours=1)) == "scheduled"
    assert db.one("select count(*) from messages") == 1
    run_job(start_scheduled_campaigns_job)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["status"], details["started_at"]) == ("scheduled", None)
    db.rows("update campaigns set scheduled_at = now() - interval '1 second'")
    run_job(start_scheduled_campaigns_job)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert details["status"] == "sending" and details["started_at"]


def test_a_scheduled_campaign_with_a_bad_template_waits(staff, add_campaign, add_customer, act, run_job, db):
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm", soon(hours=1))
    db.rows("update templates set status = 'PAUSED'")
    run_job(start_scheduled_campaigns_job)
    assert db.one("select status from campaigns") == "scheduled"  # Meta may allow it again in time
    db.rows("update campaigns set scheduled_at = now() - interval '1 second'")
    run_job(start_scheduled_campaigns_job)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["status"], details["pause_reason"]) == ("paused", "template_problem")
    assert db.rows("select alert_key, resolved_at from alerts") == [(f"campaign:{campaign}", None)]
    assert error_code(staff.post(f"/campaigns/{campaign}/resume")) == "template_problem"
    db.rows("update templates set status = 'APPROVED'")
    assert act(campaign, "resume") == "sending"
    assert db.one("select resolved_by from alerts") == staff.user.id


def test_pause_and_resume(staff, add_campaign, add_customer, act, db):
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm")
    started = staff.get(f"/campaigns/{campaign}").json()["started_at"]
    assert act(campaign, "pause") == "paused"
    assert staff.get(f"/campaigns/{campaign}").json()["pause_reason"] == "paused_by_user"
    assert error_code(staff.post(f"/campaigns/{campaign}/pause")) == "wrong_status"
    assert act(campaign, "resume") == "sending"
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["started_at"], details["pause_reason"]) == (started, None)
    assert details["messages"] == {"queued": 1}
    actions = [
        row[0] for row in db.rows("select action from audit_logs where record_type = 'campaign' order by id")
    ]
    assert actions == ["campaign.created", "campaign.confirmed", "campaign.paused", "campaign.resumed"]


def test_a_paused_schedule_keeps_its_time(add_campaign, add_customer, act, run_job, db):
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm", soon(hours=1))
    act(campaign, "pause")
    assert act(campaign, "resume") == "scheduled"
    act(campaign, "pause")
    db.rows("update campaigns set scheduled_at = now() - interval '1 second'")
    run_job(start_scheduled_campaigns_job)
    assert db.one("select status from campaigns") == "paused"
    assert act(campaign, "resume") == "sending"


def test_cancelling_skips_only_what_waits(staff, add_campaign, add_customer, act, move, db):
    sent, waiting = add_customer(), add_customer()
    campaign, other = add_campaign(), add_campaign()
    act(campaign, "confirm")
    act(other, "confirm")
    move(campaign, "sending", "accepted", contact=sent)
    assert act(campaign, "cancel") == "cancelled"
    rows = db.rows(
        "select contact_id::text, status, skip_reason from messages where campaign_id = %s", campaign
    )
    assert sorted(rows) == sorted([(sent, "accepted", None), (waiting, "skipped", "campaign_cancelled")])
    assert staff.get(f"/campaigns/{other}").json()["messages"] == {"queued": 2}
    for action in ("resume", "cancel", "pause"):
        assert error_code(staff.post(f"/campaigns/{campaign}/{action}")) == "wrong_status"


def test_cancelling_does_not_wait_for_a_sender(add_campaign, add_customer, act, run_job, db, database_url):
    add_customer()
    campaign = add_campaign()
    act(campaign, "confirm")
    with psycopg.connect(database_url) as sender:
        sender.execute("select 1 from messages for update")
        done = threading.Event()
        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(act, campaign, "cancel")
            job.add_done_callback(lambda _: done.set())
            finished = done.wait(5)
            sender.rollback()
            assert finished and job.result() == "cancelled"
    assert db.one("select status from messages") == "queued"
    run_job(complete_campaigns_job)
    assert db.rows("select status, skip_reason from messages") == [("skipped", "campaign_cancelled")]


def test_a_finished_campaign_is_completed(staff, add_campaign, add_customer, act, move, run_job, db):
    first, second = add_customer(), add_customer()
    campaign = add_campaign()
    act(campaign, "confirm")
    move(campaign, "sending", "accepted", contact=first)
    run_job(complete_campaigns_job)
    assert db.one("select status from campaigns") == "sending"
    move(campaign, "sending", contact=second)
    run_job(complete_campaigns_job)
    assert db.one("select status from campaigns") == "sending"
    move(campaign, "failed", contact=second)
    run_job(complete_campaigns_job)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert details["status"] == "completed" and details["completed_at"]
    assert details["messages"] == {"accepted": 1, "failed": 1}


def test_approval(staff, admin, add_campaign, add_customer, act, db, change_settings):
    add_customer()
    change_settings(require_admin_approval=True)
    campaign = add_campaign()
    assert act(campaign, "confirm") == "pending_approval"
    answer = staff.post(f"/campaigns/{campaign}/approve")
    assert (answer.status_code, error_code(answer)) == (403, "not_allowed")
    assert error_code(staff.post(f"/campaigns/{campaign}/resume")) == "wrong_status"
    db.rows("update templates set status = 'PAUSED'")
    assert error_code(admin.post(f"/campaigns/{campaign}/approve")) == "template_problem"
    db.rows("update templates set status = 'APPROVED'")
    assert act(campaign, "approve", browser=admin) == "sending"
    assert db.one("select approved_by from campaigns") == admin.user.id
    assert error_code(admin.post(f"/campaigns/{campaign}/approve")) == "wrong_status"


def test_approving_a_scheduled_campaign(admin, add_campaign, add_customer, act, db, change_settings):
    add_customer()
    change_settings(require_admin_approval=True)
    early, late = add_campaign(), add_campaign()
    act(early, "confirm", soon(hours=1))
    act(late, "confirm", soon(hours=1))
    assert act(early, "approve", browser=admin) == "scheduled"
    db.rows("update campaigns set scheduled_at = now() - interval '1 minute' where id = %s", late)
    assert act(late, "approve", browser=admin) == "sending"


def test_an_admin_approves_by_confirming(admin, add_campaign, add_customer, act, db, change_settings):
    add_customer()
    change_settings(require_admin_approval=True)
    assert act(add_campaign(admin), "confirm", browser=admin) == "sending"
    assert db.rows("select requires_approval, approved_by from campaigns") == [(True, admin.user.id)]


def test_a_test_message(staff, add_campaign, add_contact, act, db, move):
    contact = add_contact(phone="9876543210", name="Me")
    campaign = add_campaign()
    path = f"/campaigns/{campaign}/test"
    assert error_code(staff.post(path, {"phone": "9876543210"})) == "no_consent"
    assert error_code(staff.post(path, {"phone": "9876543211"})) == "no_consent"
    staff.post(f"/contacts/{contact['id']}/consent", {"source": "website"})
    assert staff.post(path, {"phone": "+91 98765 43210"}).status_code == 202
    assert db.rows("select contact_id::text, is_test, variables, status from messages") == [
        (contact["id"], True, {"1": "Me", "2": "20%"}, "queued")
    ]
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["status"], details["messages"]) == ("draft", {})
    log = db.rows("select details from audit_logs where action = 'campaign.tested'")
    assert log == [({},)]
    # A test does not use up the weekly limit, and the customer still gets the real message.
    for _ in range(9):
        assert staff.post(path, {"phone": "9876543210"}).status_code == 202
    assert error_code(staff.post(path, {"phone": "9876543210"})) == "too_many_tests"
    move(campaign, "sending", "accepted")
    assert staff.get(f"/campaigns/{campaign}/preview").json()["eligible"] == 1
    act(campaign, "confirm")
    assert error_code(staff.post(path, {"phone": "9876543210"})) == "wrong_status"


def test_a_test_needs_every_variable(staff, add_campaign, add_customer):
    add_customer(phone="9876543210")
    campaign = add_campaign(variables={})
    answer = staff.post(f"/campaigns/{campaign}/test", {"phone": "9876543210"})
    assert error_code(answer) == "missing_variables"


def test_cancelling_a_draft_also_stops_its_tests(staff, add_campaign, add_customer, act, db):
    add_customer(phone="9876543210")
    campaign = add_campaign()
    staff.post(f"/campaigns/{campaign}/test", {"phone": "9876543210"})
    act(campaign, "cancel")
    assert db.one("select status from messages") == "skipped"


def test_a_big_campaign(staff, add_campaign, act, db):
    db.rows(
        "insert into contacts (phone, phone_hash) select '91' || (7000000000 + n), sha256(n::text::bytea)"
        " from generate_series(1, 12000) n"
    )
    db.rows(
        "insert into consent_events (contact_id, action, source) select id, 'granted', 'test' from contacts"
    )
    campaign = add_campaign()
    assert staff.get(f"/campaigns/{campaign}/preview").json()["days_needed"] == 48
    act(campaign, "confirm")
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"queued": 12000}
