import re

from modules.auth.utils.password_util import password_problem
from modules.users.utils.temporary_password_util import new_temporary_password


def test_passwords_are_random_easy_to_read_and_allowed():
    passwords = {new_temporary_password() for _ in range(500)}
    assert len(passwords) == 500
    for password in passwords:
        assert re.fullmatch(r"([a-z2-9]{4}-){3}[a-z2-9]{4}", password)
        assert not set("ilo01") & set(password)
        assert password_problem(password, "someone@example.com") is None
