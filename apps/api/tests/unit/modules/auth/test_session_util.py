from datetime import UTC, datetime, timedelta

import pytest
from fastapi import Response

from modules.auth.utils.session_util import clear_login_cookies, set_challenge_cookie, set_login_cookies
from shared.constants.roles import Role

HTTPS = {
    "environment": "production",
    "admin_portal_origin": "https://admin.example.com",
    "staff_portal_origin": "https://staff.example.com",
}


def cookies_from(settings, portal: Role) -> list[str]:
    response = Response()
    set_login_cookies(response, settings, portal, "a", "r", datetime.now(UTC) + timedelta(hours=1))
    set_challenge_cookie(response, settings, portal, "c")
    clear_login_cookies(response, settings, portal)
    return response.headers.getlist("set-cookie")


@pytest.mark.parametrize("portal", list(Role))
def test_production_cookies_are_protected(new_settings, portal):
    for cookie in cookies_from(new_settings(**HTTPS), portal):
        assert cookie.startswith(f"{portal}_")
        assert "HttpOnly" in cookie
        assert "Secure" in cookie
        assert "samesite=strict" in cookie.lower()
        assert "domain" not in cookie.lower()  # never shared with other subdomains


def test_the_refresh_cookie_goes_only_to_auth_addresses(new_settings):
    refresh = [c for c in cookies_from(new_settings(), Role.STAFF) if c.startswith("staff_refresh")]
    assert refresh
    assert all("Path=/api/v1/auth;" in cookie for cookie in refresh)
