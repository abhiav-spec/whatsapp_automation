from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import error_code


def test_tags_are_listed_by_name_with_their_customers(db, staff):
    vip = staff.post("/tags", {"name": " vip "})
    assert vip.status_code == 201
    assert (vip.json()["name"], vip.json()["contact_count"]) == ("vip", 0)
    staff.post("/tags", {"name": "Regular"})
    staff.post("/contacts", {"phone": "9876543210", "tag_ids": [vip.json()["id"]]})
    staff.post("/contacts", {"phone": "9876543211", "tag_ids": [vip.json()["id"]]})
    tags = [(tag["name"], tag["contact_count"]) for tag in staff.get("/tags").json()]
    assert tags == [("Regular", 0), ("vip", 2)]
    assert db.one("select count(*) from audit_logs where action = 'tag.created'") == 2


def test_capital_letters_do_not_make_a_new_tag(staff):
    staff.post("/tags", {"name": "VIP"})
    assert error_code(staff.post("/tags", {"name": "vip"})) == "tag_exists"
    assert len(staff.get("/tags").json()) == 1


def test_one_tag_sent_four_times_at_once_is_saved_once(staff):
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: staff.post("/tags", {"name": "VIP"}).status_code, range(4)))
    assert sorted(results) == [201, 422, 422, 422]


@pytest.mark.parametrize(
    "body", [{}, {"name": " "}, {"name": "x" * 51}, {"name": "a\x00"}, {"name": "VIP", "color": "red"}]
)
def test_wrong_tags_are_refused(staff, body):
    assert staff.post("/tags", body).status_code == 422
