"""AI_ENGINE=lambda: the backend calls the AI engine as an AWS Lambda function over HTTP.

A small HTTP server stands in for `sam local start-api`: it turns each request into an API
Gateway (payload 2.0) event and calls the real Lambda handler, so these tests exercise the
backend -> HTTP -> Lambda handler -> engine path without Docker. The real SAM runtime is
checked separately (aws/README.md).
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from sqlalchemy import select

from app.ai import ENGINE_VERSION
from app.ai.lambda_handler import handler as lambda_handler
from app.core.config import get_settings
from app.models import User
from app.seed import seed
from app.services import ai_engine


class FakeSamApi(ThreadingHTTPServer):
    """sam local start-api stand-in. `tamper` can rewrite a successful body from `tamper_path`."""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.mode = "ok"  # ok | http500 | garbage
        self.tamper = None
        self.tamper_path = "/match"
        self.calls: list[str] = []

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


class _Handler(BaseHTTPRequestHandler):
    def _serve(self, method: str):
        server: FakeSamApi = self.server
        server.calls.append(f"{method} {self.path}")
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode() if length else None
        if server.mode == "http500":
            status, payload = 500, b'{"message": "Internal server error"}'
        elif server.mode == "garbage":
            status, payload = 200, b"<html>not json</html>"
        else:
            event = {"rawPath": self.path, "requestContext": {"http": {"method": method}}, "body": body}
            response = lambda_handler(event, None)
            status, data = response["statusCode"], json.loads(response["body"])
            if server.tamper and self.path == server.tamper_path:
                server.tamper(data)
            payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self._serve("GET")

    def do_POST(self):
        self._serve("POST")

    def log_message(self, *args):  # keep test output quiet
        pass


@pytest.fixture
def sam_api():
    server = FakeSamApi()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def use_engine(monkeypatch):
    """Switch AI_ENGINE for one test: use_engine("lambda", url)."""

    def _use(mode: str, url: str = "http://127.0.0.1:9") -> None:
        settings = get_settings().model_copy(update={"ai_engine": mode, "ai_lambda_url": url, "ai_lambda_timeout_seconds": 3})
        monkeypatch.setattr(ai_engine, "get_settings", lambda: settings)

    return _use


@pytest.fixture
def admin(db, auth):
    seed(db)
    return auth(db.scalar(select(User).where(User.email == "admin@wintercare.demo")))


def recommendations(client, headers) -> list[tuple]:
    overview = client.get("/api/matching", headers=headers).json()
    return [
        (r["request_item_id"], r["donation"]["item_id"], r["quantity"], r["rank"], r["score"], r["explanation"])
        for request in overview["requests"]
        for r in request["recommendations"]
    ]


def test_local_mode_is_the_default(client, admin):
    run = client.post("/api/matching/run", headers=admin).json()
    assert run["engine_run"] == {"runtime": "local", "note": None}
    assert client.get("/api/ai/engine", headers=admin).json() == {
        "mode": "local", "engine": ENGINE_VERSION, "lambda_url": None, "lambda_reachable": None, "detail": None,
    }


def test_lambda_mode_gives_the_same_recommendations_as_local(client, admin, sam_api, use_engine):
    client.post("/api/matching/run", headers=admin)
    local = recommendations(client, admin)

    use_engine("lambda", sam_api.url)
    run = client.post("/api/matching/run", headers=admin).json()
    assert run["engine_run"] == {"runtime": "aws-lambda", "note": None}
    assert "POST /match" in sam_api.calls
    assert recommendations(client, admin) == local
    assert (run["recommendations"], run["units_recommended"], run["units_unmet"]) == (3, 45, 30)

    overview = client.get("/api/matching", headers=admin).json()
    assert overview["last_run_engine"] == {"runtime": "aws-lambda", "note": None}

    status = client.get("/api/ai/engine", headers=admin).json()
    assert (status["mode"], status["lambda_reachable"], status["lambda_url"]) == ("aws-lambda", True, sam_api.url)


def test_lambda_mode_classifies_the_donation_form_preview(client, make_user, auth, sam_api, use_engine):
    use_engine("lambda", sam_api.url)
    from app.core.enums import UserRole

    donor = auth(make_user(UserRole.DONOR))
    body = client.post("/api/ai/classify", json={"description": "12 woollen caps, brand new, and 3 blankets in good condition"}, headers=donor).json()
    assert body["engine_run"]["runtime"] == "aws-lambda"
    assert [(i["category"], i["quantity"], i["condition"]) for i in body["items"]] == [("woollen_cap", 12, "new"), ("blanket", 3, "good")]
    assert sam_api.calls == ["POST /classify"]


def test_lambda_mode_drafts_the_request_form(client, make_user, auth, sam_api, use_engine):
    use_engine("lambda", sam_api.url)
    from app.core.enums import UserRole

    org = auth(make_user(UserRole.ORGANIZATION))
    body = client.post("/api/ai/parse-request", json={"text": "do sau kambal chahiye, turant"}, headers=org).json()
    assert body["engine_run"] == {"runtime": "aws-lambda", "note": None}
    assert [(i["category"], i["quantity"]) for i in body["items"]] == [("blanket", 200)]
    assert (body["urgency"], body["language"]) == ("critical", "hinglish")
    assert sam_api.calls == ["POST /parse-request"]


def test_request_parser_falls_back_when_the_lambda_misbehaves(client, make_user, auth, sam_api, use_engine):
    use_engine("lambda", sam_api.url)
    sam_api.mode = "garbage"
    from app.core.enums import UserRole

    org = auth(make_user(UserRole.ORGANIZATION))
    body = client.post("/api/ai/parse-request", json={"text": "do sau kambal chahiye, turant"}, headers=org).json()
    assert body["engine_run"]["runtime"] == "local"
    assert "invalid JSON" in body["engine_run"]["note"]
    assert [(i["category"], i["quantity"]) for i in body["items"]] == [("blanket", 200)]


def test_unreachable_lambda_falls_back_and_says_why(client, admin, use_engine):
    use_engine("lambda", "http://127.0.0.1:9")  # nothing listens here
    run = client.post("/api/matching/run", headers=admin).json()
    assert run["engine_run"]["runtime"] == "local"
    assert "not reachable at http://127.0.0.1:9" in run["engine_run"]["note"]
    assert run["recommendations"] == 3  # matching still works

    overview = client.get("/api/matching", headers=admin).json()
    assert "not reachable" in overview["last_run_engine"]["note"]
    status = client.get("/api/ai/engine", headers=admin).json()
    assert status["lambda_reachable"] is False
    assert status["detail"].startswith("Matching will use the built-in engine")


def _overallocate(body):
    body["needs"][0]["proposals"][0]["quantity"] = 999


def _wrong_engine(body):
    body["engine"] = "rules-v0"


def _foreign_lot(body):
    for need in body["needs"]:
        for proposal in need["proposals"]:
            proposal["donation_item_id"] = 424242


def _missing_need(body):
    body["needs"].pop()


def _fractional(body):
    body["needs"][0]["proposals"][0]["quantity"] = 2.5


@pytest.mark.parametrize(
    ("mode", "tamper", "reason"),
    [
        ("http500", None, "answered HTTP 500"),
        ("garbage", None, "invalid JSON"),
        ("ok", _wrong_engine, "runs engine 'rules-v0'"),
        ("ok", _overallocate, "more than the request needs"),
        ("ok", _foreign_lot, "not possible"),
        ("ok", _missing_need, "does not cover the requested needs"),
        ("ok", _fractional, "not possible"),
    ],
)
def test_bad_lambda_answers_are_never_used(client, admin, sam_api, use_engine, mode, tamper, reason):
    client.post("/api/matching/run", headers=admin)
    local = recommendations(client, admin)

    use_engine("lambda", sam_api.url)
    sam_api.mode, sam_api.tamper = mode, tamper
    run = client.post("/api/matching/run", headers=admin).json()
    assert run["engine_run"]["runtime"] == "local"
    assert reason in run["engine_run"]["note"]
    assert recommendations(client, admin) == local  # the built-in engine's result was used


def test_lambda_never_overrides_stock_checks(client, admin, sam_api, use_engine):
    """Even a plausible-looking Lambda answer cannot promise one lot to two needs beyond its stock."""

    def double_book(body):
        blankets = next(n for n in body["needs"] if n["category"] == "blanket")
        first = blankets["proposals"][0]  # 15 from donation A, which has exactly 15
        # The second proposal now also draws on donation A: the request total is still 20,
        # but donation A would be promised 20 of its 15 blankets.
        blankets["proposals"][1] = {**first, "rank": 2, "quantity": 5}

    use_engine("lambda", sam_api.url)
    sam_api.tamper = double_book
    run = client.post("/api/matching/run", headers=admin).json()
    assert run["engine_run"]["runtime"] == "local"
    assert "more stock than is available" in run["engine_run"]["note"]


def test_engine_status_is_admin_only(client, make_user, auth):
    from app.core.enums import UserRole

    for role in (UserRole.DONOR, UserRole.VOLUNTEER, UserRole.ORGANIZATION):
        assert client.get("/api/ai/engine", headers=auth(make_user(role))).status_code == 403
    assert client.get("/api/ai/engine").status_code == 401


# --- Cold-wave watch --------------------------------------------------------------------


def test_the_watch_runs_on_the_lambda_with_the_same_result(client, admin, sam_api, use_engine, use_weather):
    use_weather("demo")
    local = client.post("/api/appeals/run", headers=admin).json()
    assert local["run"]["runtime"] == "local" and local["appeals"]

    use_engine("lambda", sam_api.url)
    remote = client.post("/api/appeals/run", headers=admin).json()
    assert "POST /watch" in sam_api.calls
    assert (remote["run"]["runtime"], remote["run"]["note"]) == ("aws-lambda", None)
    for key in ("summary", "appeals", "covered", "no_requests"):
        assert remote[key] == local[key]


def test_the_watch_falls_back_when_the_lambda_misbehaves(client, admin, sam_api, use_engine, use_weather):
    use_weather("demo")
    use_engine("lambda", sam_api.url)
    sam_api.tamper_path = "/watch"
    sam_api.tamper = lambda body: body["appeals"][0].update(city="Atlantis")
    run = client.post("/api/appeals/run", headers=admin).json()
    assert run["run"]["runtime"] == "local"
    assert "lists an unknown city" in run["run"]["note"]
    assert "Atlantis" not in {a["city"] for a in run["appeals"]}
