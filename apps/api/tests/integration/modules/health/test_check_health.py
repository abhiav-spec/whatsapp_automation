import httpx


def test_health_needs_no_login(address):
    answer = httpx.get(address + "/health")
    assert answer.status_code == 200
    assert answer.json() == {"status": "ok", "database": "ok"}
    assert answer.headers["x-request-id"]
