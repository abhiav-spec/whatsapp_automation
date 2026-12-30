from collections.abc import Callable
from itertools import count

import pytest
from factories import Browser


@pytest.fixture
def add_contact(staff: Browser) -> Callable[..., dict]:
    """Add a made-up customer through the API."""
    numbers = count(9000000001)

    def add(**details) -> dict:
        answer = staff.post("/contacts", {"phone": str(next(numbers)), **details})
        assert answer.status_code == 201, answer.text
        return answer.json()

    return add


@pytest.fixture
def add_tag(staff: Browser) -> Callable[[str], str]:
    return lambda name: staff.post("/tags", {"name": name}).json()["id"]
