import pytest
from factories import save_user

from shared.constants.roles import Role


@pytest.fixture
def people(db, admin):
    for name, email, active in [
        ("asha", "asha@example.com", True),
        ("Bala 100%", "bala@example.com", True),
        ("Chitra", "c_1@example.com", False),
    ]:
        user = save_user(db, email=email, active=active)
        db.rows("update users set name = %s where id = %s", name, user.id)
    return admin


def names(answer):
    assert answer.status_code == 200, answer.text
    return [item["name"] for item in answer.json()["items"]]


def test_accounts_are_sorted_by_name_and_hold_nothing_private(db, people):
    answer = people.get("/users")
    assert names(answer) == ["asha", "Bala 100%", "Chitra", "Test User"]
    assert answer.json()["total"] == 4
    assert set(answer.json()["items"][0]) == {
        "id",
        "name",
        "email",
        "role",
        "is_active",
        "must_change_password",
        "locked_until",
        "last_login_at",
        "created_at",
    }
    assert "argon2" not in answer.text


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ({"search": "ASHA"}, ["asha"]),
        ({"search": "bala@"}, ["Bala 100%"]),
        ({"search": "%"}, ["Bala 100%"]),  # a plain character, not "everything"
        ({"search": "_"}, ["Chitra"]),
        ({"search": "' or 1=1 --"}, []),
        ({"role": "admin"}, ["Test User"]),
        ({"is_active": "false"}, ["Chitra"]),
        ({"is_active": "true", "role": "staff"}, ["asha", "Bala 100%"]),
    ],
)
def test_filters(people, query, expected):
    answer = people.get("/users", params=query)
    assert names(answer) == expected
    assert answer.json()["total"] == len(expected)


def test_pages(people):
    first = people.get("/users", params={"page_size": 3})
    second = people.get("/users", params={"page_size": 3, "page": 2})
    assert (names(first), names(second)) == (["asha", "Bala 100%", "Chitra"], ["Test User"])
    assert second.json()["total"] == 4
    assert names(people.get("/users", params={"page": 99})) == []


@pytest.mark.parametrize(
    "query",
    [
        {"page": 0},
        {"page": 10**30},
        {"page_size": 101},
        {"role": Role.STAFF + "x"},
        {"search": "a\x00"},
        {"search": "x" * 101},
        {"sort": "password_hash"},
    ],
)
def test_wrong_filters_are_refused(admin, query):
    assert admin.get("/users", params=query).status_code == 422
