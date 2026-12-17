"""The nightly cold-wave watch: the appeals API, the scheduled function's endpoints, and the
scheduled function itself (aws/watch_handler.py) against the real API, without Docker."""

import importlib.util
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.ai import ENGINE_VERSION
from app.core.config import get_settings
from app.core.enums import UserRole
from app.main import app
from app.models import AIRecommendation, ColdWaveWatch, DistributionRecord, DonationItem, User
from app.seed import seed

AWS_DIR = Path(__file__).resolve().parents[2] / "aws"
TOKEN = "watch-token-for-tests-0123456789-abcdefghij"
STORY_APPEALS = [
    ("Leh", "severe_cold_wave", 30, [("gloves", 25), ("thermal_wear", 5)]),
    ("Srinagar", "cold_wave", 30, [("sleeping_bag", 30)]),
    ("Jaipur", "watch", 25, [("jacket", 25)]),
]


@pytest.fixture
def story(db, use_weather):
    """The full demo story under the demo cold wave (the seed also runs the watch once)."""
    use_weather("demo")
    seed(db, story=True)
    return db


@pytest.fixture
def admin(db, auth):
    return auth(db.scalar(select(User).where(User.email == "admin@wintercare.demo")))


@pytest.fixture
def watch_token():
    """Configure WATCH_TOKEN, which switches the scheduled function's endpoints on."""
    settings = get_settings().model_copy(update={"watch_token": TOKEN})
    app.dependency_overrides[get_settings] = lambda: settings
    yield TOKEN
    app.dependency_overrides.pop(get_settings, None)


def appeals_of(body: dict) -> list[tuple]:
    return [
        (a["city"], a["level"], a["short_total"], [(i["category"], i["short"]) for i in a["items"]])
        for a in body["appeals"]
    ]


# --- Appeals API ----------------------------------------------------------------------


def test_before_the_first_watch_there_are_no_appeals(client):
    assert client.get("/api/public/appeals").json() == {"run": None, "forecast_source": None, "summary": None, "appeals": []}


def test_the_seed_raises_tonights_appeals(client, story):
    body = client.get("/api/public/appeals").json()
    assert appeals_of(body) == STORY_APPEALS
    assert body["summary"] == "10 cities face cold-wave conditions. Warmth is still missing in Leh, Srinagar and Jaipur."
    assert body["forecast_source"] == "demo"
    assert {k: body["run"][k] for k in ("trigger", "runtime", "stale")} == {"trigger": "seed", "runtime": "local", "stale": False}
    # Public: city-level numbers only, no admin detail.
    assert set(body) == {"run", "forecast_source", "summary", "appeals"}
    assert set(body["run"]) == {"trigger", "runtime", "ran_at", "for_date", "stale"}


def test_admins_see_the_full_report_and_can_run_the_watch(client, story, admin):
    report = client.get("/api/appeals/report", headers=admin).json()
    assert (report["run"]["trigger"], report["run"]["run_by"]) == ("seed", None)
    assert [c["city"] for c in report["covered"]] == ["Delhi", "Lucknow", "Shimla"]
    assert [c["city"] for c in report["no_requests"]] == ["Manali", "Chandigarh", "Dehradun", "Mussoorie"]
    assert report["schedule"] == {
        "expression": "cron(0 18 * * ? *)",
        "timezone": "Asia/Kolkata",
        "description": "Every evening at 18:00 IST, before the night's cold sets in.",
        "token_configured": False,
    }

    run = client.post("/api/appeals/run", headers=admin).json()
    assert appeals_of(run) == STORY_APPEALS
    assert {k: run["run"][k] for k in ("trigger", "runtime", "engine", "note", "run_by")} == {
        "trigger": "admin", "runtime": "local", "engine": ENGINE_VERSION, "note": None, "run_by": "Asha Iyer",
    }
    assert run["run"]["id"] == report["run"]["id"] + 1


def test_the_watch_never_allocates(client, story, admin):
    def snapshot():
        return (
            story.scalar(select(func.count(AIRecommendation.id))),
            story.scalar(select(func.count(DistributionRecord.id))),
            story.scalar(select(func.sum(DonationItem.quantity_allocated))),
        )

    before = snapshot()
    client.post("/api/appeals/run", headers=admin)
    story.expire_all()
    assert snapshot() == before


def test_new_stock_closes_an_appeal_at_the_next_watch(client, story, admin, make_user, auth):
    donor = auth(make_user(UserRole.DONOR))
    donation = client.post(
        "/api/donations",
        headers=donor,
        json={
            "description": "30 new sleeping bags rated to minus ten.",
            "pickup_city": "Srinagar",
            "items": [{"category": "sleeping_bag", "condition": "new", "quantity": 30}],
        },
    ).json()
    assert client.post(f"/api/donations/{donation['id']}/approve", headers=admin).status_code == 200
    assert [a[0] for a in appeals_of(client.post("/api/appeals/run", headers=admin).json())] == ["Leh", "Jaipur"]


@pytest.mark.parametrize("path", ["/api/appeals/report", "/api/appeals/run"])
def test_the_report_and_running_the_watch_are_for_admins(client, story, make_user, auth, path):
    donor = auth(make_user(UserRole.DONOR))
    call = client.get if path.endswith("report") else client.post
    assert call(path, headers=donor).status_code == 403
    assert call(path).status_code == 401


# --- The scheduled function's endpoints ---------------------------------------------------


def test_internal_endpoints_are_off_without_a_token(client, story):
    assert client.get("/api/internal/watch-input").status_code == 404
    assert client.post("/api/internal/watch-report", json={}).status_code == 404


def test_internal_endpoints_need_the_token(client, story, watch_token):
    assert client.get("/api/internal/watch-input").status_code == 401
    wrong = {"Authorization": "Bearer " + "x" * 40}
    assert client.get("/api/internal/watch-input", headers=wrong).status_code == 401
    assert client.post("/api/internal/watch-report", headers=wrong, json={}).status_code == 401


def test_watch_input_is_what_the_engine_reads(client, story, watch_token):
    body = client.get("/api/internal/watch-input", headers={"Authorization": f"Bearer {watch_token}"}).json()
    assert set(body) == {"today", "forecasts", "needs", "lots", "blocked_pairs", "requests"}
    assert len(body["forecasts"]) == 16 and body["forecasts"]["Leh"]["source"] == "demo"
    assert {r["city"] for r in body["requests"]} >= {"Leh", "Srinagar", "Jaipur", "Delhi"}


def _report(client, watch_token) -> dict:
    from app.ai.lambda_handler import watch

    data = client.get("/api/internal/watch-input", headers={"Authorization": f"Bearer {watch_token}"}).json()
    return watch(data)


@pytest.mark.parametrize(
    ("tamper", "message"),
    [
        (lambda r: r.update(engine="rules-v0"), "comes from engine 'rules-v0'"),
        (lambda r: r["appeals"][0].update(city="Atlantis"), "an unknown city"),
        (lambda r: r["covered"].append(dict(r["covered"][0])), "a city twice"),
        (lambda r: r["appeals"][0].update(items=[]), "expected shape"),
        (lambda r: r["appeals"][0].update(short_total=-5), "expected shape"),
        (lambda r: r.update(cities_at_risk=3), "does not add up"),
    ],
)
def test_reports_that_do_not_add_up_are_refused(client, story, watch_token, tamper, message):
    report = _report(client, watch_token)
    tamper(report)
    response = client.post("/api/internal/watch-report", headers={"Authorization": f"Bearer {watch_token}"}, json=report)
    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_a_good_report_is_stored_as_the_scheduled_run(client, story, watch_token):
    report = _report(client, watch_token)
    response = client.post("/api/internal/watch-report", headers={"Authorization": f"Bearer {watch_token}"}, json=report)
    assert response.status_code == 201
    assert response.json()["appeals"] == 3
    body = client.get("/api/public/appeals").json()
    assert (body["run"]["trigger"], body["run"]["runtime"]) == ("schedule", "aws-lambda")
    assert appeals_of(body) == STORY_APPEALS


# --- The scheduled function (aws/watch_handler.py) ----------------------------------------


def load_watch_handler():
    spec = importlib.util.spec_from_file_location("watch_handler", AWS_DIR / "watch_handler.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BackendStandIn(ThreadingHTTPServer):
    """The backend at WINTERCARE_API_URL: forwards each request to the FastAPI app."""

    def __init__(self, client):
        super().__init__(("127.0.0.1", 0), _Forward)
        self.client = client

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


class _Forward(BaseHTTPRequestHandler):
    def _forward(self, method: str):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {name: value for name in ("Authorization", "Content-Type") if (value := self.headers.get(name))}
        response = self.server.client.request(method, self.path, content=body, headers=headers)
        self.send_response(response.status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response.content)))
        self.end_headers()
        self.wfile.write(response.content)

    def do_GET(self):
        self._forward("GET")

    def do_POST(self):
        self._forward("POST")

    def log_message(self, *args):
        pass


@pytest.fixture
def backend(client):
    server = BackendStandIn(client)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


def test_the_scheduled_function_raises_the_appeals(client, story, watch_token, backend, monkeypatch):
    monkeypatch.setenv("WINTERCARE_API_URL", backend.url + "/")
    monkeypatch.setenv("WATCH_TOKEN", watch_token)
    result = load_watch_handler().handler({"source": "wintercare.nightly-watch"}, None)
    assert result["status"] == "ok" and result["engine"] == ENGINE_VERSION
    assert result["appeals"] == ["Leh: 30 items short", "Srinagar: 30 items short", "Jaipur: 25 items short"]

    stored = story.get(ColdWaveWatch, result["watch_id"])
    assert (stored.trigger, stored.runtime, stored.note) == ("schedule", "aws-lambda", None)
    assert appeals_of(client.get("/api/public/appeals").json()) == STORY_APPEALS


@pytest.mark.parametrize(
    ("url", "token", "message"),
    [
        ("", TOKEN, "WINTERCARE_API_URL is not set"),
        ("backend", "short", "WATCH_TOKEN is not set"),
        ("backend", "y" * 40, "answered HTTP 401: Invalid watch token."),
        ("http://127.0.0.1:9", TOKEN, "the backend is not reachable at http://127.0.0.1:9/api/internal/watch-input"),
    ],
)
def test_a_failed_scheduled_run_says_why(client, story, watch_token, backend, monkeypatch, url, token, message):
    monkeypatch.setenv("WINTERCARE_API_URL", backend.url if url == "backend" else url)
    monkeypatch.setenv("WATCH_TOKEN", token)
    module = load_watch_handler()
    with pytest.raises(module.WatchFailed, match=message.replace("(", r"\(")):
        module.handler({}, None)
    assert client.get("/api/public/appeals").json()["run"]["trigger"] == "seed"  # nothing new stored
