import pytest
from factories import save_user


def test_activity_shows_only_what_this_user_did_newest_first(db, admin, open_browser):
    ravi = save_user(db, email="ravi@example.com")
    browser = open_browser("staff")
    browser.login(ravi.email)
    browser.post("/auth/logout")
    admin.patch(f"/users/{ravi.id}", {"name": "Ravi"})  # done to Ravi, not by him
    body = admin.get(f"/users/{ravi.id}/activity").json()
    assert [item["action"] for item in body["items"]] == ["auth.logout", "auth.login"]
    assert body["items"][0]["ip_address"] == "127.0.0.1"
    assert body["next_before"] is None
    assert admin.get(f"/users/{admin.user.id}/activity").json()["items"][0]["action"] == "user.renamed"


def test_pages_join_without_gaps(db, admin):
    ravi = save_user(db, email="ravi@example.com")
    for number in range(5):
        db.rows("insert into audit_logs (user_id, action) values (%s, %s)", ravi.id, f"test.{number}")
    found, before = [], None
    for _ in range(3):
        params = {"limit": 2, **({"before": before} if before else {})}
        body = admin.get(f"/users/{ravi.id}/activity", params=params).json()
        found += [item["action"] for item in body["items"]]
        before = body["next_before"]
    assert found == ["test.4", "test.3", "test.2", "test.1", "test.0"]
    assert before is None


def test_a_full_last_page_has_no_next(db, admin):
    ravi = save_user(db, email="ravi@example.com")
    db.rows("insert into audit_logs (user_id, action) values (%s, 'a'), (%s, 'b')", ravi.id, ravi.id)
    assert admin.get(f"/users/{ravi.id}/activity", params={"limit": 2}).json()["next_before"] is None


@pytest.mark.parametrize("query", [{"before": 0}, {"before": 2**63}, {"limit": 0}, {"limit": 101}, {"x": 1}])
def test_wrong_pages_are_refused(admin, query):
    assert admin.get(f"/users/{admin.user.id}/activity", params=query).status_code == 422
