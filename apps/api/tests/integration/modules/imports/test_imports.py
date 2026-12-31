import asyncio
import csv
import io
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import psycopg
import pytest
from factories import error_code, save_user, wait_for_locks

from modules.imports.services import process_import_service
from modules.imports.services.process_import_service import ImportJob, process_import
from shared.utils.time_util import INDIA

HEADER = "name,phone,consent,consent source,consent date,tags"


def make_file(*lines) -> bytes:
    return "\n".join([HEADER, *lines]).encode()


def finish(browser, answer) -> dict:
    """Wait until the background work is done."""
    assert answer.status_code == 202, answer.text
    stop_at = time.monotonic() + 15
    while True:
        body = browser.get(f"/imports/{answer.json()['id']}").json()
        if body["status"] != "processing":
            return body
        assert time.monotonic() < stop_at, "The upload did not finish"
        time.sleep(0.03)


def totals(body):
    return tuple(body[f"{name}_rows"] for name in ("total", "added", "merged", "rejected"))


def people(db):
    query = "select name, phone, consent_status::text from contacts order by phone"
    return db.rows(query)


def test_a_file_from_start_to_end(db, staff):
    file = make_file(
        'Asha,98765 43210,yes,billing form,01/02/2026,"VIP, Pune"',
        "Bala,+91-98765-43211,Yes,website,2026-02-01,vip",
        "Asha again,098765 43210,yes,billing form,01/02/2026,New",
        "Chitra,98765,yes,billing form,01/02/2026,",
        "Dev,98765 43212,,,,",
    )
    answer = staff.upload(file, "/home/ravi/list.csv")
    assert (answer.json()["status"], answer.json()["file_name"]) == ("processing", "list.csv")
    body = finish(staff, answer)
    assert (body["status"], body["error"]) == ("completed", None)
    assert totals(body) == (5, 3, 1, 1)
    assert body["completed_at"] >= body["created_at"]
    assert people(db) == [
        ("Asha", "919876543210", "granted"),
        ("Bala", "919876543211", "granted"),
        ("Dev", "919876543212", "none"),
    ]
    tags = {tag["name"]: tag["contact_count"] for tag in staff.get("/tags").json()}
    assert tags == {"New": 1, "Pune": 1, "VIP": 2}
    assert db.one("select count(*) from contacts where created_by = %s", staff.user.id) == 3


def test_the_proof_of_consent_is_saved(db, staff):
    body = finish(staff, staff.upload(make_file("Asha,9876543210,yes,shop visit,01/02/2026,")))
    row = db.rows("select source, proof_note, user_id, import_id::text, occurred_at from consent_events")[0]
    assert row[:4] == ("shop_visit", "Row 2 of the uploaded file", staff.user.id, body["id"])
    assert row[4] == datetime(2026, 2, 1, tzinfo=INDIA)


def test_the_audit_log_has_totals_but_no_personal_details(db, staff):
    body = finish(staff, staff.upload(make_file("Asha,9876543210,,,,VIP", "Bala,1,,,,")))
    query = "select user_id, record_id, details from audit_logs where action = 'contact.imported'"
    assert db.rows(query) == [(staff.user.id, body["id"], {"added": 1, "merged": 0, "rejected": 1})]
    assert db.one("select count(*) from audit_logs where action = 'tag.created'") == 1
    assert "Asha" not in str(db.rows("select details from audit_logs"))


def test_saved_customers_keep_their_name_and_get_new_tags(db, staff, add_contact, add_tag):
    add_contact(phone="9876543210", name="Asha Rao", tag_ids=[add_tag("Old")])
    add_contact(phone="9876543211")
    file = make_file("ASHA,9876543210,,,,new", "Bala,9876543211,,,,OLD")
    assert totals(finish(staff, staff.upload(file))) == (2, 0, 2, 0)
    assert [row[0] for row in people(db)] == ["Asha Rao", "Bala"]
    links = db.rows(
        "select c.name, t.name from contact_tags join contacts c on c.id = contact_id"
        " join tags t on t.id = tag_id"
    )
    assert set(links) == {("Asha Rao", "new"), ("Asha Rao", "Old"), ("Bala", "Old")}


def test_a_file_never_undoes_a_stop(db, admin, staff, add_contact):
    stopped = add_contact(phone="9876543210")["id"]
    erased = add_contact(phone="9876543211")["id"]
    for contact in (stopped, erased):
        staff.post(f"/contacts/{contact}/opt-out", {"source": "phone_call"})
    admin.http.delete(f"/contacts/{erased}", headers={"X-CSRF-Token": admin.csrf})
    lines = [f"A,987654321{i},yes,website,01/02/2026," for i in range(2)]
    assert totals(finish(staff, staff.upload(make_file(*lines)))) == (2, 1, 1, 0)
    assert [row[2] for row in people(db) if row[1]] == ["opted_out", "opted_out"]


def test_the_same_file_twice_changes_nothing(db, staff):
    file = make_file("Asha,9876543210,yes,website,01/02/2026,VIP")
    finish(staff, staff.upload(file))
    assert totals(finish(staff, staff.upload(file))) == (1, 0, 1, 0)
    assert db.one("select count(*) from contacts") == 1
    assert db.one("select count(*) from consent_events") == 1


def test_only_a_newer_consent_is_added(db, staff):
    for date in ("02/02/2026", "01/02/2026", "03/02/2026"):
        finish(staff, staff.upload(make_file(f"Asha,9876543210,yes,website,{date},")))
    assert db.one("select count(*) from consent_events") == 2
    assert db.one(
        "select consented_at = max(occurred_at) from consent_events, contacts group by consented_at"
    )


def test_rejected_rows_can_be_downloaded(staff):
    file = make_file("=1+1,98765,,,,", "Bala,9876543211,yes,,,", "Chitra,9876543212,,,,")
    body = finish(staff, staff.upload(file))
    answer = staff.get(f"/imports/{body['id']}/rejections")
    assert answer.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(answer.content.decode("utf-8-sig"))))
    assert rows == [
        ["row in your file", "name", "phone", "reason"],
        ["2", "'=1+1", "98765", "This is not an Indian mobile number with 10 digits"],
        ["3", "Bala", "9876543211", "Consent needs a source and a date"],
    ]


def test_staff_see_only_their_own_uploads(db, admin, staff, open_browser):
    path = f"/imports/{finish(staff, staff.upload(make_file('Asha,1,,,,')))['id']}"
    save_user(db, email="other@example.com")
    other = open_browser("staff")
    other.login("other@example.com")
    for browser, status in ((other, 404), (admin, 200)):
        assert browser.get(path).status_code == status
        assert browser.get(path + "/rejections").status_code == status


@pytest.mark.parametrize(
    ("data", "name", "code"),
    [
        (b"hello", "a.pdf", "wrong_file"),
        (b"name,phone\nAsha,9876543210", "a.csv", "wrong_file"),
        (HEADER.encode(), "a.csv", "wrong_file"),
    ],
)
def test_a_wrong_file_is_refused_at_once(db, staff, data, name, code):
    answer = staff.upload(data, name)
    assert (answer.status_code, error_code(answer)) == (422, code)
    assert db.one("select count(*) from imports") == 0


def test_a_request_without_a_file_is_refused(staff):
    headers = {"X-CSRF-Token": staff.csrf}
    answers = [
        staff.post("/contacts/import", {"file": "x"}),
        staff.http.post("/contacts/import", data={"file": "x"}, headers=headers),
        staff.http.post("/contacts/import", headers=headers),
        staff.http.post("/contacts/import", files={"other": ("a.csv", b"x")}, headers=headers),
    ]
    assert [error_code(answer) for answer in answers] == ["wrong_input"] * 4


def test_a_request_must_tell_its_size_first(db, staff):
    # Otherwise the 10 MB limit could be avoided.
    good = staff.http.build_request(
        "POST", "/contacts/import", files={"file": ("a.csv", make_file("A,1,,,,"))}
    )
    headers = {"X-CSRF-Token": staff.csrf, "Content-Type": good.headers["content-type"]}
    answer = staff.http.post("/contacts/import", content=iter([good.read()]), headers=headers)
    assert (answer.status_code, error_code(answer)) == (422, "wrong_input")
    assert db.one("select count(*) from imports") == 0


def test_a_file_over_10_mb_is_refused(staff):
    answer = staff.upload(b"x" * (10 * 1024 * 1024 + 20_000))
    assert (answer.status_code, error_code(answer)) == (413, "file_too_large")


def test_uploads_are_limited(staff):
    results = [staff.upload(b"x", "a.pdf").status_code for _ in range(11)]
    assert results == [422] * 10 + [429]


def test_a_problem_found_later_saves_nothing_and_is_explained(db, staff):
    lines = [f"A,{9000000000 + i},,,,tag{i}" for i in range(101)]
    body = finish(staff, staff.upload(make_file(*lines)))
    assert (body["status"], body["error"]) == (
        "failed",
        "This file has more than 100 different tags. Check that column.",
    )
    assert db.one("select count(*) from contacts") + db.one("select count(*) from tags") == 0


def test_a_fault_halfway_saves_nothing(db, staff, monkeypatch, caplog):
    async def broken(*args):
        raise RuntimeError("made-up fault 9876543210")

    monkeypatch.setattr(process_import_service, "add_rejections", broken)
    body = finish(staff, staff.upload(make_file("Asha,9876543210,yes,website,01/02/2026,VIP")))
    assert body["status"] == "failed"
    assert "Please upload the file again" in body["error"]
    for table in ("contacts", "tags", "consent_events"):
        assert db.one(f"select count(*) from {table}") == 0  # noqa: S608 - fixed text from this file
    assert "RuntimeError" in caplog.text and "9876543210" not in caplog.text


def test_an_upload_is_marked_as_failed_after_the_server_stopped(db, database_url, staff):
    import_id = db.one(
        "insert into imports (user_id, file_name) values (%s, 'a.csv') returning id", staff.user.id
    )
    path = f"/imports/{import_id}"
    assert staff.get(path).json()["status"] == "processing"  # it only just started
    db.rows("update imports set created_at = now() - interval '3 minutes'")
    with psycopg.connect(database_url) as worker:
        worker.execute("select 1 from imports for update")
        assert staff.get(path).json()["status"] == "processing"  # slow, but still working
    body = staff.get(path).json()
    assert body["status"] == "failed" and "The server stopped" in body["error"]


def test_a_finished_upload_is_never_read_again(db, app, staff):
    body = finish(staff, staff.upload(make_file("Asha,9876543210,,,,")))
    job = ImportJob(body["id"], staff.user.id, make_file("Bala,9876543211,,,,"), "a.csv", None)
    asyncio.run(_run(app, job))
    assert [row[0] for row in people(db)] == ["Asha"]


async def _run(app, job):
    from shared.database.engine import create_engine
    from shared.database.session import create_session_factory

    engine = create_engine(app.state.settings.sqlalchemy_url)
    try:
        await process_import(create_session_factory(engine), app.state.settings, job)
    finally:
        await engine.dispose()


def test_two_files_with_the_same_people_at_the_same_moment(db, database_url, staff):
    numbers = range(9000000000, 9000000300)
    files = [
        make_file(*(f"A,{n},yes,website,01/02/2026,t" for n in order)) for order in (numbers, numbers[::-1])
    ]
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(2) as pool:
        holder.execute("select pg_advisory_xact_lock(hashtext('imports'))")
        answers = list(pool.map(staff.upload, files))
        wait_for_locks(db, 2)
        holder.rollback()
        bodies = [finish(staff, answer) for answer in answers]
    assert sorted(totals(body) for body in bodies) == [(300, 0, 300, 0), (300, 300, 0, 0)]
    assert db.one("select count(*) from consent_events") == 300


def test_erasing_a_customer_also_cleans_the_rejected_rows(db, admin, staff):
    file = make_file("Asha,+91 98765-43210,yes,,,", "Bala,9876543211,yes,,,", "Asha,9876543210,,,,")
    finish(staff, staff.upload(file))
    contact_id = db.one("select id from contacts")
    admin.http.delete(f"/contacts/{contact_id}", headers={"X-CSRF-Token": admin.csrf})
    rows = db.rows("select row_number, raw_name, raw_phone from import_rejections order by 1")
    assert rows == [(2, None, None), (3, "Bala", "9876543211")]


def test_rejected_rows_are_deleted_after_30_days(db, staff):
    finish(staff, staff.upload(make_file("Asha,1,,,,")))
    finish(staff, staff.upload(make_file("Bala,2,,,,")))
    db.rows("update import_rejections set created_at = now() - interval '31 days' where raw_name = 'Asha'")
    finish(staff, staff.upload(make_file("Chitra,3,,,,")))
    assert [row[0] for row in db.rows("select raw_name from import_rejections order by id")] == [
        "Bala",
        "Chitra",
    ]
