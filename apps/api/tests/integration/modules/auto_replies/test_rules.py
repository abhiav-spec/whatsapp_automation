"""The three APIs."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from factories import error_code

from core.example_replies import EXAMPLES, add_example_replies

OFFER = {"name": "Offer", "action": "reply", "keywords": ["offer"], "reply_text": "20% off"}
MENU = {"name": "Menu", "action": "menu", "reply_text": "OFFER or PRICE?"}


def stop_rule(admin) -> dict:
    return next(rule for rule in admin.get("/auto-replies").json() if rule["action"] == "opt_out")


def test_stop_is_there_from_the_start(admin):
    (rule,) = admin.get("/auto-replies").json()
    assert (rule["action"], rule["keywords"], rule["is_active"]) == ("opt_out", ["stop", "unsubscribe"], True)


def test_create_and_list(admin, db):
    details = {
        **OFFER,
        "keywords": [" Special  OFFER! ", "ऑफर", "special offer"],
        "reply_text": " Line 1\nLine 2 ",
    }
    answer = admin.post("/auto-replies", details)
    assert answer.status_code == 201, answer.text
    rule = answer.json()
    assert rule["keywords"] == ["special offer", "ऑफर"]
    assert (rule["reply_text"], rule["language"], rule["is_active"]) == ("Line 1\nLine 2", "en", True)
    assert admin.get("/auto-replies").json()[1] == rule
    log = "select user_id, record_id, details::text from audit_logs where action = 'auto_reply.created'"
    assert db.rows(log) == [(admin.user.id, rule["id"], "{}")]
    assert db.one("select updated_by from auto_reply_rules where name = 'Offer'") == admin.user.id


def test_change(admin, new_admin, db):
    rule = admin.post("/auto-replies", OFFER).json()
    path = f"/auto-replies/{rule['id']}"
    second = new_admin("second@example.com")
    change = {"name": "Sale", "reply_text": "30% off", "keywords": ["sale"], "language": "hi"}
    answer = second.patch(path, change)
    assert answer.status_code == 200, answer.text
    new = answer.json()
    assert {name: new[name] for name in change} == change
    assert new["updated_at"] > rule["updated_at"]
    assert db.one("select updated_by from auto_reply_rules where name = 'Sale'") == second.user.id
    assert admin.patch(path, {"is_active": False}).json()["keywords"] == ["sale"]
    assert admin.get("/auto-replies").json()[1]["is_active"] is False
    logs = db.rows("select details from audit_logs where action = 'auto_reply.updated' order by id")
    assert logs == [
        ({"changed": ["keywords", "language", "name", "reply_text"]},),
        ({"changed": ["is_active"]},),
    ]


def test_a_keyword_can_be_given_to_another_reply(admin):
    rule = admin.post("/auto-replies", OFFER).json()
    assert error_code(admin.post("/auto-replies", OFFER)) == "keyword_taken"
    other = admin.post("/auto-replies", {**OFFER, "keywords": ["sale"]}).json()
    taken = admin.patch(f"/auto-replies/{other['id']}", {"keywords": ["sale", "offer"]})
    assert (taken.status_code, error_code(taken)) == (422, "keyword_taken")
    assert admin.get("/auto-replies").json()[2]["keywords"] == ["sale"]
    switched_off = admin.patch(f"/auto-replies/{rule['id']}", {"is_active": False, "keywords": []})
    assert switched_off.status_code == 200, switched_off.text
    assert admin.patch(f"/auto-replies/{other['id']}", {"keywords": ["offer"]}).status_code == 200
    again = admin.patch(f"/auto-replies/{rule['id']}", {"is_active": True})
    assert error_code(again) == "keyword_needed"


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"keywords": []}, "keyword_needed"),
        ({"keywords": ["Stop!"]}, "keyword_means_stop"),
        ({"action": "menu"}, "no_keywords"),
        ({"action": "menu", "keywords": ["stop"]}, "keyword_means_stop"),
        ({"action": "opt_out", "is_active": False, "keywords": ["leave"]}, "stop_always_on"),
        ({"keywords": ["!!!"]}, "wrong_input"),
        ({"keywords": ["x" * 51]}, "wrong_input"),
        ({"keywords": [f"word {number}" for number in range(21)]}, "wrong_input"),
        ({"reply_text": "  "}, "wrong_input"),
        ({"reply_text": "x" * 4097}, "wrong_input"),
        ({"reply_text": "a\x00b"}, "wrong_input"),
        ({"name": ""}, "wrong_input"),
        ({"language": "fr"}, "wrong_input"),
        ({"action": "delete"}, "wrong_input"),
        ({"color": "red"}, "wrong_input"),
    ],
)
def test_wrong_input(admin, db, change, code):
    answer = admin.post("/auto-replies", {**OFFER, **change})
    assert (answer.status_code, error_code(answer)) == (422, code)
    assert db.one("select count(*) from auto_reply_rules") == 1


def test_wrong_changes(admin):
    path = f"/auto-replies/{stop_rule(admin)['id']}"
    assert error_code(admin.patch(path, {"is_active": False})) == "stop_always_on"
    assert error_code(admin.patch(path, {"keywords": []})) == "keyword_needed"
    assert error_code(admin.patch(path, {})) == "wrong_input"
    assert error_code(admin.patch(path, {"action": "reply"})) == "wrong_input"
    assert admin.patch(path, {"reply_text": "Goodbye"}).status_code == 200
    assert error_code(admin.patch(f"/auto-replies/{uuid4()}", {"name": "x"})) == "not_found"


def test_one_menu_for_each_language(admin):
    first = admin.post("/auto-replies", MENU).json()
    assert error_code(admin.post("/auto-replies", MENU)) == "menu_exists"
    hindi = admin.post("/auto-replies", {**MENU, "language": "hi"})
    assert hindi.status_code == 201
    path = f"/auto-replies/{hindi.json()['id']}"
    assert error_code(admin.patch(path, {"language": "en"})) == "menu_exists"
    assert admin.patch(f"/auto-replies/{first['id']}", {"is_active": False}).status_code == 200
    assert admin.patch(path, {"language": "en"}).status_code == 200


def test_two_admins_at_the_same_moment(admin, new_admin, db):
    browsers = [admin, new_admin("second@example.com")]
    with ThreadPoolExecutor() as pool:
        answers = list(pool.map(lambda browser: browser.post("/auto-replies", OFFER), browsers))
    assert sorted(answer.status_code for answer in answers) == [201, 422]
    assert db.one("select count(*) from auto_reply_rules") == 2


def test_only_admins(admin, staff, open_browser):
    path = f"/auto-replies/{stop_rule(admin)['id']}"
    for browser, status in ((staff, 403), (open_browser("admin"), 401)):
        assert browser.get("/auto-replies").status_code == status
        assert browser.post("/auto-replies", OFFER).status_code == status
        assert browser.patch(path, {"name": "x"}).status_code == status


def test_the_examples(admin, run_work):
    admin.post("/auto-replies", OFFER)
    assert run_work(add_example_replies) == [example.name for example in EXAMPLES[1:]]
    assert run_work(add_example_replies) == []
    assert len(admin.get("/auto-replies").json()) == 1 + 1 + len(EXAMPLES) - 1


def test_no_examples_in_production(new_settings, monkeypatch, capsys):
    from core import cli

    settings = new_settings(
        environment="production",
        admin_portal_origin="https://admin.example.com",
        staff_portal_origin="https://staff.example.com",
    )
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr("sys.argv", ["cli", "add-example-replies"])
    assert cli.main() == 1
    assert "only for testing" in capsys.readouterr().err
