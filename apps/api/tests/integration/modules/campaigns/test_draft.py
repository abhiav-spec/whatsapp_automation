"""Create, change, find and preview drafts."""

from uuid import uuid4

import pytest
from factories import VARIABLES, Role, error_code, save_user


@pytest.fixture
def other_staff(db, open_browser):
    browser = open_browser("staff")
    browser.user = save_user(db, Role.STAFF, email="other@example.com")
    browser.login("other@example.com")
    return browser


def test_a_new_campaign_is_a_draft(staff, add_template, db):
    template = add_template()
    answer = staff.post("/campaigns", {"name": " Diwali ", "template_id": template})
    assert answer.status_code == 201
    campaign = answer.json()
    assert (campaign["name"], campaign["status"], campaign["template_id"]) == ("Diwali", "draft", template)
    assert campaign["created_by"] == str(staff.user.id)
    assert campaign["audience"] == {"all_customers": False, "tag_ids": [], "match": "any"}
    assert db.one("select count(*) from messages") == 0
    log = db.rows("select user_id, record_type, record_id from audit_logs where action = 'campaign.created'")
    assert log == [(staff.user.id, "campaign", campaign["id"])]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"name": " "}, "wrong_input"),
        ({"template_id": str(uuid4())}, "unknown_template"),
        ({"audience": {"tag_ids": [str(uuid4())]}}, "unknown_tag"),
        ({"audience": {"tag_ids": [str(uuid4())], "all_customers": True}}, "wrong_input"),
        ({"variables": {"1": {"use": "phone", "text": "x"}}}, "wrong_input"),
        ({"status": "sending"}, "wrong_input"),
    ],
)
def test_wrong_details_are_refused(staff, add_template, add_campaign, db, change, code):
    draft = {"name": "Diwali", "template_id": add_template("good")}
    answer = staff.post("/campaigns", draft | change)
    assert (answer.status_code, error_code(answer)) == (422, code)
    assert db.one("select count(*) from campaigns") == 0
    saved = add_campaign()
    assert error_code(staff.patch(f"/campaigns/{saved}", change)) == code
    assert staff.get(f"/campaigns/{saved}").json()["name"] == "Diwali"


def test_an_unapproved_template_cannot_be_chosen(staff, add_template, add_campaign):
    waiting = add_template("waiting", status="PENDING")
    assert error_code(staff.post("/campaigns", {"name": "A", "template_id": waiting})) == "template_problem"
    answer = staff.patch(f"/campaigns/{add_campaign()}", {"template_id": waiting})
    assert error_code(answer) == "template_problem"


def test_only_what_is_sent_changes(staff, add_campaign, add_tag, add_template, db):
    campaign = add_campaign()
    before = staff.get(f"/campaigns/{campaign}").json()
    after = staff.patch(f"/campaigns/{campaign}", {"name": "Holi"}).json()
    assert after == {key: before[key] for key in after} | {"name": "Holi"}
    tag = add_tag("VIP")
    news = add_template("news", "Hello")
    change = {"template_id": news, "variables": {}, "audience": {"tag_ids": [tag], "match": "all"}}
    after = staff.patch(f"/campaigns/{campaign}", change).json()
    assert (after["name"], after["template_id"], after["variables"]) == ("Holi", news, {})
    assert after["audience"] == {"all_customers": False, "tag_ids": [tag], "match": "all"}
    logs = db.rows("select details from audit_logs where action = 'campaign.updated' order by id")
    assert logs == [({"changed": ["name"]},), ({"changed": ["audience", "template_id", "variables"]},)]
    assert staff.patch(f"/campaigns/{campaign}", {}).status_code == 422
    assert staff.patch(f"/campaigns/{campaign}", {"name": None}).status_code == 422


def test_staff_cannot_reach_a_campaign_of_someone_else(staff, other_staff, admin, add_campaign, db):
    campaign = add_campaign()
    path = f"/campaigns/{campaign}"
    assert other_staff.get("/campaigns").json()["total"] == 0
    assert other_staff.get("/campaigns", params={"created_by": str(staff.user.id)}).json()["total"] == 0
    answers = [
        other_staff.get(path),
        other_staff.get(path + "/preview"),
        other_staff.patch(path, {"name": "X"}),
    ]
    answers += [
        other_staff.post(f"{path}/{action}", {}) for action in ("confirm", "pause", "resume", "cancel")
    ]
    answers.append(other_staff.post(path + "/test", {"phone": "9876543210"}))
    assert {answer.status_code for answer in answers} == {404}
    assert db.rows("select name, status from campaigns") == [("Diwali", "draft")]
    assert admin.get(path).status_code == 200
    assert admin.patch(path, {"name": "By admin"}).status_code == 200
    assert staff.get(path).json()["created_by"] == str(staff.user.id)


def test_the_list(staff, admin, add_campaign, act):
    first, second = add_campaign(name="Diwali 100%"), add_campaign(name="Holi")
    add_campaign(admin, name="Admin news")
    act(first, "cancel")

    def names(browser, **filters):
        return [item["name"] for item in browser.get("/campaigns", params=filters).json()["items"]]

    assert names(staff) == ["Holi", "Diwali 100%"]
    assert names(admin) == ["Admin news", "Holi", "Diwali 100%"]
    assert names(admin, created_by=str(staff.user.id)) == ["Holi", "Diwali 100%"]
    assert names(staff, status="cancelled") == ["Diwali 100%"]
    assert names(staff, search="0%") == names(staff, search="%") == ["Diwali 100%"]
    assert names(staff, search="hol", status="draft") == ["Holi"]
    page = staff.get("/campaigns", params={"page": 2, "page_size": 1}).json()
    assert (page["total"], page["items"][0]["id"]) == (2, first)
    item = staff.get("/campaigns").json()["items"][0]
    assert (item["id"], item["template_name"], item["created_by_name"]) == (second, "offer", "Test User")
    assert staff.get("/campaigns", params={"status": "nothing"}).status_code == 422


def test_the_preview(staff, add_campaign, add_customer, db):
    stopped = add_customer()
    staff.post(f"/contacts/{stopped}/opt-out", {"source": "phone_call"})
    add_customer(consent=False)
    first, second = add_customer(name="Asha"), add_customer(name="Asha")
    preview = staff.get(f"/campaigns/{add_campaign()}/preview").json()
    assert first != second
    assert preview == {
        "can_confirm": True,
        "problems": [],
        "missing_variables": [],
        "customers": 4,
        "eligible": 2,
        "blocked": {"no_consent": 1, "opted_out": 1, "weekly_limit": 0},
        "sample": {"header": "", "body": "Hi Asha, get 20% off.", "footer": "Reply STOP", "buttons": []},
        "estimated_cost": "2.04",
        "days_needed": 1,
    }
    assert db.one("select count(*) from messages") == 0


def test_the_preview_of_an_unfinished_draft(staff, add_campaign, add_template, db):
    campaign = add_campaign(variables={"1": VARIABLES["1"]}, audience={})
    preview = staff.get(f"/campaigns/{campaign}/preview").json()
    assert (preview["can_confirm"], preview["problems"]) == (False, ["missing_variables", "no_audience"])
    assert preview["missing_variables"] == ["2"]
    assert preview["sample"]["body"] == "Hi friend, get {{2}} off."
    assert (preview["estimated_cost"], preview["days_needed"]) == ("0.00", 0)
    db.rows("update templates set status = 'PAUSED'")
    staff.patch(f"/campaigns/{campaign}", {"audience": {"all_customers": True}, "variables": VARIABLES})
    preview = staff.get(f"/campaigns/{campaign}/preview").json()
    assert preview["problems"] == ["template_problem", "no_customers"]


def test_the_preview_knows_the_daily_limit(staff, app, add_campaign, add_customer, db):
    for _ in range(3):
        add_customer()
    campaign = add_campaign()
    number = app.state.settings.whatsapp_phone_number_id

    def days():
        return staff.get(f"/campaigns/{campaign}/preview").json()["days_needed"]

    assert days() == 1
    db.rows("insert into whatsapp_account (phone_number_id, daily_limit) values (%s, 2)", number)
    assert days() == 2
    db.rows("update whatsapp_account set is_unlimited = true")
    assert days() == 1


def test_tags_choose_the_customers(staff, add_campaign, add_customer, add_tag):
    vip, delhi, unused = add_tag("VIP"), add_tag("Delhi"), add_tag("Unused")
    add_customer(tag_ids=[vip])
    add_customer(tag_ids=[vip, delhi])
    add_customer(tag_ids=[delhi])
    add_customer()

    def count(**audience):
        campaign = add_campaign(audience=audience)
        return staff.get(f"/campaigns/{campaign}/preview").json()["eligible"]

    assert count(tag_ids=[vip]) == 2
    assert count(tag_ids=[vip, delhi]) == 3
    assert count(tag_ids=[vip, delhi], match="all") == 1
    assert count(tag_ids=[unused]) == 0
    assert count(all_customers=True) == 4


def test_nobody_gets_in_without_a_login(open_browser, admin, staff, app):
    path = f"/campaigns/{uuid4()}"
    actions = ["test", "confirm", "approve", "pause", "resume", "cancel"]
    apis = [("POST", "/campaigns"), ("GET", "/campaigns"), ("GET", path), ("PATCH", path)]
    apis += [("GET", path + "/preview"), *(("POST", f"{path}/{action}") for action in actions)]
    stranger = open_browser("staff")
    assert {stranger.http.request(*api).status_code for api in apis} == {401}
    staff.csrf = ""
    changes = [api for api in apis if api[0] != "GET"]
    assert {error_code(staff.http.request(*api)) for api in changes} == {"csrf_failed"}
    known = {
        (method.upper(), address.replace("/api/v1", "").replace("{campaign_id}", path.split("/")[-1]))
        for address, methods in app.openapi()["paths"].items()
        for method in methods
        if address.startswith("/api/v1/campaigns")
    }
    assert known == set(apis)
