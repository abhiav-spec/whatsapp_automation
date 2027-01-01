"""A pretend WhatsApp server. Tests decide what it answers. It never contacts Meta."""

import json
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

TOKEN = "made-up-token-for-tests"  # noqa: S105
PHONE_NUMBER_ID = "100000000000001"
APP_SECRET = "made-up-app-secret"  # noqa: S105
VERIFY_TOKEN = "made-up-verify-token"  # noqa: S105
GOOD = {
    "id": PHONE_NUMBER_ID,
    "display_phone_number": "+1 555-000-0001",
    "quality_rating": "GREEN",
    "status": "CONNECTED",
    "whatsapp_business_manager_messaging_limit": "TIER_250",
}


def template(name: str = "offer", body: str = "Hi {{1}}, get {{2}} off.", *parts: dict, **changes) -> dict:
    components = [*parts, {"type": "BODY", "text": body}]
    good = {"language": "en", "category": "MARKETING", "status": "APPROVED", "components": components}
    return {"id": f"id-{name}", "name": name, **good, **changes}


class FakeMeta:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.reset()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                url = urlsplit(self.path)
                query = {name: values[0] for name, values in parse_qs(url.query).items()}
                fake.requests.append(
                    {
                        "path": url.path,
                        "fields": set(query.pop("fields", "").split(",")),
                        "authorization": self.headers.get("Authorization"),
                        **query,
                    }
                )
                status, body = fake.status, fake.body
                if url.path.endswith("/message_templates") and fake.good:
                    body = fake.template_page(query.get("after"))
                if fake.while_answering:
                    fake.while_answering()
                time.sleep(fake.delay)
                try:
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(body)))
                    if status == 302:
                        self.send_header("Location", fake.address + "/other")
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # the client did not wait

            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with fake.lock:
                    fake.sent.append(body)
                    fake.requests.append({"path": self.path, "authorization": self.headers["Authorization"]})
                    number = len(fake.sent)
                status, answer = fake.status, fake.body
                if fake.good:
                    answer = json.dumps(
                        {"messages": [{"id": f"wamid.{number}", "message_status": "accepted"}]}
                    )
                    answer = answer.encode()
                if fake.while_answering:
                    fake.while_answering()
                time.sleep(fake.delay)
                try:
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(answer)))
                    self.end_headers()
                    self.wfile.write(answer)
                except OSError:
                    pass  # the client did not wait

            def log_message(self, *_) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def reset(self) -> None:
        self.requests: list[dict] = []
        self.sent: list[dict] = []  # bodies of the messages
        self.delay = 0.0
        self.while_answering: Callable[[], None] | None = None
        self.pages: list[list[dict]] = [[]]
        self.answer()

    def template_page(self, after: str | None) -> bytes:
        number = int(after or 0)
        paging = {"cursors": {"before": "x", "after": str(number + 1)}}
        if number + 1 < len(self.pages):
            paging["next"] = "http://127.0.0.1:1/another-server"  # must never be opened
        return json.dumps({"data": self.pages[number], "paging": paging}).encode()

    def answer(self, **changes) -> None:
        """A good answer, with some values changed. None leaves a value out."""
        self.answer_raw(json.dumps({k: v for k, v in {**GOOD, **changes}.items() if v is not None}))
        self.good = True

    def fail(self, code: int | None, status: int = 400) -> None:
        text = f"Secret text from Meta about {TOKEN}"
        self.answer_raw(json.dumps({"error": {"message": text, "code": code}}), status)

    def answer_raw(self, body: str, status: int = 200) -> None:
        self.status, self.body, self.good = status, body.encode(), False

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
