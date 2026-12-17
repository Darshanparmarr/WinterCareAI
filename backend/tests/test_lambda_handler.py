"""The AWS Lambda adapter for the AI engine (app/ai/lambda_handler.py) and its packaging.

These run in the normal test suite without Docker. The same sample events in aws/events are
used with `sam local invoke` against the real Lambda runtime.
"""

import base64
import json
import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from app.ai import ENGINE_VERSION, lambda_handler
from app.ai.appeals import RequestInfo, plan_appeals
from app.ai.lambda_handler import handler
from app.ai.coldwave import Forecast, Night
from app.ai.matching import Lot, Need, recommend
from app.ai.priority import PriorityInput, analyse_priority
from app.ai.request_parser import parse_request
from app.core.enums import ItemCategory, ItemCondition, Urgency

AWS_DIR = Path(__file__).resolve().parents[2] / "aws"


def sample(name: str) -> dict:
    return json.loads((AWS_DIR / "events" / name).read_text(encoding="utf-8"))


def http_event(method: str, path: str, body=None, *, raw: str | None = None) -> dict:
    return {
        "rawPath": path,
        "requestContext": {"http": {"method": method}},
        "body": raw if raw is not None else (None if body is None else json.dumps(body)),
    }


def call(event: dict) -> tuple[int, dict]:
    response = handler(event, None)
    assert response["headers"]["Content-Type"] == "application/json"
    return response["statusCode"], json.loads(response["body"])


# --- Sample events (also used with sam local invoke) -----------------------------------


def test_health():
    status, body = call(sample("health.json"))
    assert status == 200
    assert body == {"status": "ok", "service": "WinterCare AI engine", "engine": ENGINE_VERSION, "runtime": "aws-lambda"}


def test_classify_sample_flags_unlisted_socks():
    status, body = call(sample("classify.json"))
    assert status == 200
    assert body["status"] == "review"
    assert [(i["category"], i["quantity"]) for i in body["items"]] == [("sleeping_bag", 4), ("socks", 10)]
    assert any(c["category"] == "socks" and c["level"] == "warning" for c in body["checks"])


def test_parse_request_sample_reads_hindi_like_the_engine():
    event = sample("parse_request.json")
    status, body = call(event)
    assert status == 200
    assert body == parse_request(json.loads(event["body"])["text"])
    assert [(i["category"], i["quantity"]) for i in body["items"]] == [("blanket", 40), ("jacket", 20)]
    assert (body["people_affected"], body["urgency"], body["city"], body["language"]) == (60, "critical", "Delhi", "hi")


def test_priority_sample_matches_the_engine_called_directly():
    status, body = call(sample("priority.json"))
    assert status == 200
    expected = analyse_priority(
        PriorityInput(
            urgency=Urgency.CRITICAL,
            people_affected=60,
            city="Leh",
            submitted_at=datetime(2026, 12, 17, 4, tzinfo=UTC),
            description="Sixty people in temporary housing have no thermal layers. Night temperatures are below -15 °C.",
            requested={ItemCategory.THERMAL_WEAR: 30, ItemCategory.GLOVES: 25},
            remaining={ItemCategory.THERMAL_WEAR: 30, ItemCategory.GLOVES: 25},
            eligible_stock={ItemCategory.THERMAL_WEAR: 25},
            forecast=Forecast(
                "live",
                tuple(
                    Night(date(2026, 12, 17 + i), low)
                    for i, low in enumerate((-12.5, -13.8, -16.0, -19.2, -21.0, -20.4, -17.0))
                ),
            ),
        ),
        now=datetime(2026, 12, 17, 10, tzinfo=UTC),
    )
    assert body == expected
    assert body["level"] == "critical"
    assert body["cold_outlook"]["level"] == "severe_cold_wave"
    assert body["cold_outlook"]["spell"] == {"start": "2026-12-20", "end": "2026-12-22", "nights": 3, "low_c": -21.0}
    assert body["human_review"] == "required"
    assert sum(f["max_points"] for f in body["factors"]) == 100


def test_match_sample_reproduces_the_worked_example():
    status, body = call(sample("match.json"))
    assert status == 200
    assert body["human_review"] == "required"
    by_item = {need["request_item_id"]: need for need in body["needs"]}

    blankets = by_item[1]
    assert [(p["donation_id"], p["quantity"]) for p in blankets["proposals"]] == [(1, 15), (2, 5)]
    assert blankets["recommended"] == 20 and blankets["unmet"] == 0
    assert all(p["explanation"] and len(p["factors"]) == 4 for p in blankets["proposals"])

    thermals = by_item[2]
    assert [(p["donation_id"], p["quantity"]) for p in thermals["proposals"]] == [(4, 25)]
    assert thermals["unmet"] == 5
    assert [(e["donation_id"], "hygiene" in e["reason"]) for e in thermals["excluded"]] == [(5, True)]

    # The more urgent request is served first.
    assert [need["request_id"] for need in body["needs"]] == [2, 1]


def test_match_result_is_the_engine_result():
    """The Lambda adds no logic of its own: same proposals as calling recommend() in-process."""
    payload = json.loads(sample("match.json")["body"])
    needs = [
        Need(**{**n, "category": ItemCategory(n["category"]), "priority_score": float(n["priority_score"]),
                "submitted_at": datetime.fromisoformat(n["submitted_at"])})
        for n in payload["needs"]
    ]
    lots = [
        Lot(**{**lot, "category": ItemCategory(lot["category"]), "condition": ItemCondition(lot["condition"]),
               "latitude": float(lot["latitude"]), "longitude": float(lot["longitude"])})
        for lot in payload["lots"]
    ]
    direct = recommend(needs, lots)
    _, body = call(sample("match.json"))
    assert [[(p["donation_item_id"], p["quantity"], p["score"]) for p in n["proposals"]] for n in body["needs"]] == [
        [(p.donation_item_id, p.quantity, p.score) for p in r.proposals] for r in direct
    ]


def test_blocked_pairs_are_never_proposed():
    payload = json.loads(sample("match.json")["body"])
    payload["blocked_pairs"] = [[1, 1]]  # an admin rejected donation item 1 for request item 1
    status, body = call(http_event("POST", "/match", payload))
    assert status == 200
    blankets = next(n for n in body["needs"] if n["request_item_id"] == 1)
    assert [(p["donation_id"], p["quantity"]) for p in blankets["proposals"]] == [(2, 10)]
    assert blankets["unmet"] == 10
    assert any(e["donation_id"] == 1 and "rejected" in e["reason"] for e in blankets["excluded"])


# --- Validation ---------------------------------------------------------------------------


def test_watch_sample_raises_the_srinagar_appeal():
    status, body = call(sample("watch.json"))
    assert status == 200
    assert body["summary"] == "2 cities face cold-wave conditions. Warmth is still missing in Srinagar."
    [appeal] = body["appeals"]
    assert appeal["message_en"] == (
        "Cold wave in Srinagar from Tue 22 Dec, with lows down to −7 °C. Still needed: 30 sleeping bags, for 45 people."
    )
    assert appeal["message_hi"].startswith("श्रीनगर में मंगलवार, 22 दिसंबर से शीत लहर")
    assert [c["city"] for c in body["covered"]] == ["Shimla"]


def test_watch_result_is_the_engine_result():
    payload = json.loads(sample("watch.json")["body"])
    forecasts = {
        city: Forecast(f["source"], tuple(Night(date.fromisoformat(n["date"]), n["low_c"]) for n in f["nights"]))
        for city, f in payload["forecasts"].items()
    }
    needs = [
        Need(**{**n, "category": ItemCategory(n["category"]), "submitted_at": datetime(2026, 12, 17, 4, tzinfo=UTC)})
        for n in payload["needs"]
    ]
    lots = [Lot(**{**lot, "category": ItemCategory(lot["category"]), "condition": ItemCondition(lot["condition"])}) for lot in payload["lots"]]
    requests = [RequestInfo(**r) for r in payload["requests"]]
    expected = plan_appeals(forecasts, needs, lots, requests, date(2026, 12, 19))
    assert call(sample("watch.json")) == (200, json.loads(json.dumps(expected, ensure_ascii=False)))


def watch_body(**changes) -> dict:
    payload = json.loads(sample("watch.json")["body"])
    payload.update(changes)
    return payload


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (watch_body(today="tonight"), "today must be a date such as 2026-12-19."),
        (watch_body(forecasts=[]), "forecasts must be an object."),
        (watch_body(forecasts={"Leh": {"source": "guess", "nights": []}}), "forecasts.Leh.source must be one of:"),
        (watch_body(forecasts={"Leh": {"source": "demo", "nights": [{"date": "2026-12-19", "low_c": -200}]}}),
         "forecasts.Leh.nights[0].low_c must be a number from -90 to 60."),
        (watch_body(requests=[{"request_id": 1, "city": "Srinagar"}, {"request_id": 1, "city": "Shimla"}]),
         "requests contains a duplicate id."),
        (watch_body(requests=[{"request_id": 1, "city": "Srinagar", "people_affected": 0}]),
         "requests[0].people_affected must be a whole number from 1 to 1000000."),
        (watch_body(requests=[{"request_id": 1, "city": "Srinagar"}]), "every need's request_id must be listed in requests."),
        (watch_body(forecasts={f"City {i}": {"source": "demo", "nights": []} for i in range(51)}),
         "forecasts may hold at most 50 cities."),
    ],
)
def test_bad_watch_input_is_rejected_with_a_message(payload, message):
    status, body = call(http_event("POST", "/watch", payload))
    assert status == 400
    assert body["error"].startswith(message)


def test_invalid_sample_returns_readable_400():
    status, body = call(sample("invalid.json"))
    assert status == 400
    assert body == {"error": "urgency must be one of: low, medium, high, critical."}


@pytest.mark.parametrize(
    ("path", "payload", "message"),
    [
        ("/classify", {}, "body.description is required."),
        ("/classify", {"description": "ab"}, "description must be text of 3 to 1000 characters."),
        ("/classify", {"description": "4 blankets", "items": [{"category": "blanket", "condition": "new", "quantity": True}]},
         "items[0].quantity must be a whole number from 1 to 1000000."),
        ("/classify", {"description": "4 blankets", "items": [{"category": "rug", "condition": "new", "quantity": 4}]},
         "items[0].category must be one of:"),
        ("/priority", {"urgency": "high", "city": "Leh", "submitted_at": "yesterday", "description": "Cold."},
         "submitted_at must be an ISO 8601 date-time"),
        ("/priority", {"urgency": "high", "city": "Leh", "submitted_at": "2026-12-17T04:00:00Z", "description": "Cold.",
                       "items": [{"category": "blanket", "requested": 5, "remaining": 6}]},
         "items[0].remaining must be a whole number from 0 to 5."),
        ("/priority", {"urgency": "high", "city": "Leh", "submitted_at": "2026-12-17T04:00:00Z", "description": "Cold.",
                       "items": [{"category": "blanket", "requested": 5}, {"category": "blanket", "requested": 2}]},
         "items[1].category: blanket is listed twice."),
        ("/match", {"needs": [], "lots": "none"}, "lots must be a list."),
        ("/parse-request", {}, "body.text is required."),
        ("/parse-request", {"text": "ab"}, "text must be text of 3 to 1000 characters."),
        ("/parse-request", {"text": ["40 kambal"]}, "text must be text of 3 to 1000 characters."),
        ("/match", {"needs": [], "lots": [], "blocked_pairs": [[1]]}, "blocked_pairs[0] must be [request_item_id, donation_item_id]."),
    ],
)
def test_bad_input_is_rejected_with_a_message(path, payload, message):
    status, body = call(http_event("POST", path, payload))
    assert status == 400
    assert body["error"].startswith(message)


def test_duplicate_ids_are_rejected():
    payload = json.loads(sample("match.json")["body"])
    payload["lots"].append(dict(payload["lots"][0]))
    status, body = call(http_event("POST", "/match", payload))
    assert (status, body) == (400, {"error": "lots contains a duplicate id."})


def test_list_size_is_capped():
    payload = {"description": "blankets", "items": [{"category": "blanket", "condition": "new", "quantity": 1}] * 51}
    status, body = call(http_event("POST", "/classify", payload))
    assert (status, body) == (400, {"error": "items may hold at most 50 entries."})


@pytest.mark.parametrize(("raw", "message"), [("{not json", "valid JSON"), ("[1, 2]", "a JSON object")])
def test_body_must_be_a_json_object(raw, message):
    status, body = call(http_event("POST", "/classify", raw=raw))
    assert status == 400
    assert message in body["error"]


# --- Routing and event formats ------------------------------------------------------------


def test_unknown_route_and_wrong_method():
    assert call(http_event("GET", "/secrets"))[0] == 404
    assert call(http_event("GET", "/classify")) == (405, {"error": "Method not allowed."})


def test_rest_api_event_with_stage_prefix_and_base64_body():
    """REST API (payload 1.0) events, e.g. /Prod/classify, and binary-safe bodies work too."""
    body = json.dumps({"description": "10 blankets, brand new"}).encode()
    event = {"httpMethod": "POST", "path": "/Prod/classify", "isBase64Encoded": True, "body": base64.b64encode(body).decode()}
    status, result = call(event)
    assert status == 200
    assert result["items"][0]["category"] == "blanket"


def test_unexpected_errors_do_not_leak_details(monkeypatch, caplog):
    def broken(_body):
        raise RuntimeError("database password is hunter2")

    monkeypatch.setitem(lambda_handler.ROUTES, ("GET", "health"), broken)
    status, body = call(http_event("GET", "/health"))
    assert (status, body) == (500, {"error": "Internal error in the AI engine."})
    assert "hunter2" in caplog.text  # in the function's log for the operator, not in the response


# --- Packaging ------------------------------------------------------------------------------


def test_staged_package_is_the_engine_only(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("stage_engine", AWS_DIR / "stage_engine.py")
    stage_engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stage_engine)

    files = stage_engine.stage(tmp_path / "engine")  # also runs the standard-library-only import check
    staged = sorted(p.relative_to(tmp_path / "engine").as_posix() for p in (tmp_path / "engine").rglob("*") if p.is_file())
    assert staged == sorted(files)
    assert "app/ai/lambda_handler.py" in staged and "app/ai/appeals.py" in staged
    assert "watch_handler.py" in staged  # the nightly watch's handler, at the top level
    assert not any(name.endswith((".env", ".db")) or "/models/" in name or "/api/" in name for name in staged)


def test_template_points_at_the_handler_and_staged_code():
    template = (AWS_DIR / "template.yaml").read_text(encoding="utf-8")
    assert re.search(r"^\s+Handler: app\.ai\.lambda_handler\.handler$", template, re.M)
    assert re.search(r"^\s+CodeUri: \.build/engine/$", template, re.M)
    assert re.search(r"^\s+Runtime: python3\.13$", template, re.M)
    routes = set(re.findall(r"Path: (/[\w-]+)\s+Method: (\w+)", template))
    assert routes == {(f"/{route}", method) for method, route in lambda_handler.ROUTES}


def test_template_schedules_the_nightly_watch():
    template = (AWS_DIR / "template.yaml").read_text(encoding="utf-8")
    watch = template[template.index("  ColdWaveWatchFunction:"):]
    assert re.search(r"^\s+Handler: watch_handler\.handler$", watch, re.M)
    assert re.search(r"^\s+CodeUri: \.build/engine/$", watch, re.M)
    assert re.search(r"^\s+Type: ScheduleV2$", watch, re.M)
    assert "ScheduleExpression: cron(0 18 * * ? *)" in watch
    assert "ScheduleExpressionTimezone: Asia/Kolkata" in watch
    assert sample("nightly_watch.json") == json.loads(re.search(r"Input: '(.+)'", watch).group(1))


def priority_body(**forecast) -> dict:
    body = json.loads(sample("priority.json")["body"])
    body["forecast"] = forecast
    return body


@pytest.mark.parametrize(
    ("forecast", "message"),
    [
        ({"source": "guess", "nights": []}, "forecast.source must be one of: live, demo."),
        ({"source": "live"}, "forecast.nights is required."),
        ({"source": "live", "nights": [{"date": "19-12-2026", "low_c": 1}]}, "forecast.nights[0].date must be a date such as 2026-12-19."),
        ({"source": "live", "nights": [{"date": "2026-12-19", "low_c": "cold"}]}, "forecast.nights[0].low_c must be a number from -90 to 60."),
        (
            {"source": "live", "nights": [{"date": "2026-12-19", "low_c": 1}, {"date": "2026-12-19", "low_c": 2}]},
            "forecast.nights lists the same date twice.",
        ),
        (
            {"source": "live", "nights": [{"date": f"2026-12-{d:02d}", "low_c": 1} for d in range(1, 18)]},
            "forecast.nights may hold at most 16 entries.",
        ),
    ],
)
def test_invalid_forecast_returns_readable_400(forecast, message):
    status, body = call(http_event("POST", "/priority", priority_body(**forecast)))
    assert status == 400
    assert body == {"error": message}


def test_priority_without_a_forecast_uses_typical_lows():
    payload = json.loads(sample("priority.json")["body"])
    del payload["forecast"]
    status, body = call(http_event("POST", "/priority", payload))
    assert status == 200
    assert body["cold_outlook"] is None
