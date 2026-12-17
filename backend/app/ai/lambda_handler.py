"""AWS Lambda entry point for the WinterCare AI engine.

Serves the same rule-based engine the FastAPI backend uses, behind an HTTP API:

    GET  /health    engine name and version
    POST /classify  donation description (+ optional item lines) -> items, conditions, checks
    POST /priority  relief request (+ optional night-time forecast) -> priority score with
                    explained factors, caveats and the cold-wave outlook
    POST /match     open needs + available stock -> ranked, explained recommendations
    POST /parse-request  a relief request said or typed in Hindi, Hinglish or English
                    -> a draft of the request form (items, people, urgency, city, place)
    POST /watch     every city's forecast + open needs + available stock -> tonight's
                    cold-wave appeals: what each city at risk will still be short of

The nightly cold-wave watch (aws/watch_handler.py) is a second, scheduled function that runs
the /watch logic of this module.

The engine is pure functions and this module uses only the standard library, so the Lambda
package is just the engine's source (see aws/stage_engine.py). It is built and run locally
with the AWS SAM CLI (sam build, sam local invoke, sam local start-api); it is not deployed.

The engine only recommends. Nothing here allocates stock: in WinterCare a human administrator
approves every allocation.
"""

import base64
import json
import logging
import time
from dataclasses import asdict
from datetime import UTC, date, datetime

from app.ai import ENGINE_VERSION
from app.ai.appeals import RequestInfo, plan_appeals
from app.ai.classifier import classify_donation
from app.ai.coldwave import SOURCES, Forecast, Night
from app.ai.matching import Lot, Need, recommend
from app.ai.priority import PriorityInput, analyse_priority
from app.ai.request_parser import parse_request
from app.core.enums import CATEGORY_LABELS, ItemCategory, ItemCondition, Urgency

logger = logging.getLogger()
logger.setLevel(logging.INFO)

MAX_DESCRIPTION = 1000
MAX_LINES = 50  # item lines in one classify or priority call
MAX_RECORDS = 1000  # needs or lots in one match call
MAX_NIGHTS = 16  # forecast nights in one priority call (Open-Meteo forecasts up to 16 days)
MAX_CITIES = 50  # city forecasts in one watch call


class BadRequest(ValueError):
    """Invalid input; reported to the caller as HTTP 400 with this message."""


# --- Input parsing --------------------------------------------------------------------


def _field(data: dict, key: str, where: str = "body"):
    if key not in data or data[key] is None:
        raise BadRequest(f"{where}.{key} is required.")
    return data[key]


def _text(value, name: str, *, min_length: int = 1, max_length: int = MAX_DESCRIPTION) -> str:
    if not isinstance(value, str) or not min_length <= len(value.strip()) <= max_length:
        raise BadRequest(f"{name} must be text of {min_length} to {max_length} characters.")
    return value.strip()


def _int(value, name: str, *, minimum: int = 0, maximum: int = 1_000_000) -> int:
    # bool is a subclass of int; true/false is never a valid count.
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise BadRequest(f"{name} must be a whole number from {minimum} to {maximum}.")
    return value


def _number(value, name: str, *, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
        raise BadRequest(f"{name} must be a number from {minimum} to {maximum}.")
    return float(value)


def _enum(enum_type, value, name: str):
    try:
        return enum_type(value)
    except ValueError:
        allowed = ", ".join(member.value for member in enum_type)
        raise BadRequest(f"{name} must be one of: {allowed}.") from None


def _timestamp(value, name: str) -> datetime:
    """ISO 8601. A time without a zone is taken as UTC, as the backend stores it."""
    if not isinstance(value, str):
        raise BadRequest(f"{name} must be an ISO 8601 date-time, e.g. 2026-12-17T08:30:00Z.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise BadRequest(f"{name} must be an ISO 8601 date-time, e.g. 2026-12-17T08:30:00Z.") from None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _date(value, name: str) -> date:
    if not isinstance(value, str):
        raise BadRequest(f"{name} must be a date such as 2026-12-19.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise BadRequest(f"{name} must be a date such as 2026-12-19.") from None


def _list(value, name: str, maximum: int) -> list:
    if not isinstance(value, list):
        raise BadRequest(f"{name} must be a list.")
    if len(value) > maximum:
        raise BadRequest(f"{name} may hold at most {maximum} entries.")
    return value


def _object(value, name: str) -> dict:
    if not isinstance(value, dict):
        raise BadRequest(f"{name} must be an object.")
    return value


def _forecast(value, name: str = "forecast") -> Forecast | None:
    """{"source": "live" | "demo", "nights": [{"date": "2026-12-19", "low_c": 1.8}, ...]} or absent."""
    if value is None:
        return None
    data = _object(value, name)
    source = _field(data, "source", name)
    if source not in SOURCES:
        raise BadRequest(f"{name}.source must be one of: {', '.join(SOURCES)}.")
    nights = []
    for i, raw in enumerate(_list(_field(data, "nights", name), f"{name}.nights", MAX_NIGHTS)):
        night, at = _object(raw, f"{name}.nights[{i}]"), f"{name}.nights[{i}]"
        nights.append(
            Night(
                date=_date(_field(night, "date", at), f"{at}.date"),
                low_c=_number(_field(night, "low_c", at), f"{at}.low_c", minimum=-90, maximum=60),
            )
        )
    if len({night.date for night in nights}) != len(nights):
        raise BadRequest(f"{name}.nights lists the same date twice.")
    return Forecast(source=source, nights=tuple(nights))


def _needs(body: dict) -> list[Need]:
    needs = []
    for i, raw in enumerate(_list(_field(body, "needs"), "needs", MAX_RECORDS)):
        n, at = _object(raw, f"needs[{i}]"), f"needs[{i}]"
        needs.append(
            Need(
                request_item_id=_int(_field(n, "request_item_id", at), f"{at}.request_item_id", minimum=1, maximum=2**31),
                request_id=_int(_field(n, "request_id", at), f"{at}.request_id", minimum=1, maximum=2**31),
                category=_enum(ItemCategory, _field(n, "category", at), f"{at}.category"),
                remaining=_int(_field(n, "remaining", at), f"{at}.remaining", minimum=1),
                priority_score=_number(_field(n, "priority_score", at), f"{at}.priority_score", minimum=0, maximum=100),
                priority_level=_enum(Urgency, _field(n, "priority_level", at), f"{at}.priority_level").value,
                latitude=_number(_field(n, "latitude", at), f"{at}.latitude", minimum=-90, maximum=90),
                longitude=_number(_field(n, "longitude", at), f"{at}.longitude", minimum=-180, maximum=180),
                organization=_text(_field(n, "organization", at), f"{at}.organization", max_length=200),
                submitted_at=_timestamp(_field(n, "submitted_at", at), f"{at}.submitted_at"),
            )
        )
    _unique("needs", [n.request_item_id for n in needs])
    return needs


def _lots(body: dict) -> list[Lot]:
    lots = []
    for i, raw in enumerate(_list(_field(body, "lots"), "lots", MAX_RECORDS)):
        lot, at = _object(raw, f"lots[{i}]"), f"lots[{i}]"
        lots.append(
            Lot(
                donation_item_id=_int(_field(lot, "donation_item_id", at), f"{at}.donation_item_id", minimum=1, maximum=2**31),
                donation_id=_int(_field(lot, "donation_id", at), f"{at}.donation_id", minimum=1, maximum=2**31),
                category=_enum(ItemCategory, _field(lot, "category", at), f"{at}.category"),
                condition=_enum(ItemCondition, _field(lot, "condition", at), f"{at}.condition"),
                available=_int(_field(lot, "available", at), f"{at}.available"),
                latitude=_number(_field(lot, "latitude", at), f"{at}.latitude", minimum=-90, maximum=90),
                longitude=_number(_field(lot, "longitude", at), f"{at}.longitude", minimum=-180, maximum=180),
                city=_text(_field(lot, "city", at), f"{at}.city", max_length=100),
            )
        )
    _unique("lots", [lot.donation_item_id for lot in lots])
    return lots


def _blocked(body: dict) -> frozenset[tuple[int, int]]:
    blocked = set()
    for i, pair in enumerate(_list(body.get("blocked_pairs", []), "blocked_pairs", MAX_RECORDS)):
        if not isinstance(pair, list) or len(pair) != 2:
            raise BadRequest(f"blocked_pairs[{i}] must be [request_item_id, donation_item_id].")
        blocked.add((_int(pair[0], f"blocked_pairs[{i}][0]", maximum=2**31), _int(pair[1], f"blocked_pairs[{i}][1]", maximum=2**31)))
    return frozenset(blocked)


def _unique(name: str, ids: list[int]) -> None:
    if len(ids) != len(set(ids)):
        raise BadRequest(f"{name} contains a duplicate id.")


# --- Routes ---------------------------------------------------------------------------


def health(_body: dict) -> dict:
    return {"status": "ok", "service": "WinterCare AI engine", "engine": ENGINE_VERSION, "runtime": "aws-lambda"}


def classify(body: dict) -> dict:
    """{"description": str, "items": [{"category", "condition", "quantity"}]?}"""
    description = _text(_field(body, "description"), "description", min_length=3)
    lines = None
    if body.get("items") is not None:
        lines = []
        for i, raw in enumerate(_list(body["items"], "items", MAX_LINES)):
            line = _object(raw, f"items[{i}]")
            lines.append(
                (
                    _enum(ItemCategory, _field(line, "category", f"items[{i}]"), f"items[{i}].category"),
                    _enum(ItemCondition, _field(line, "condition", f"items[{i}]"), f"items[{i}].condition"),
                    _int(_field(line, "quantity", f"items[{i}]"), f"items[{i}].quantity", minimum=1),
                )
            )
    return classify_donation(description, lines)


def priority(body: dict) -> dict:
    """Relief request -> priority analysis.

    {"urgency", "people_affected"?, "city", "submitted_at", "description",
     "items": [{"category", "requested", "remaining"?}], "eligible_stock": {category: n}?, "as_of"?,
     "forecast": {"source": "live" | "demo", "nights": [{"date", "low_c"}]}?}
    """
    urgency = _enum(Urgency, _field(body, "urgency"), "urgency")
    people = body.get("people_affected")
    people = None if people is None else _int(people, "people_affected", minimum=1)
    city = _text(_field(body, "city"), "city", max_length=100)
    submitted_at = _timestamp(_field(body, "submitted_at"), "submitted_at")
    description = _text(_field(body, "description"), "description")

    requested: dict[ItemCategory, int] = {}
    remaining: dict[ItemCategory, int] = {}
    items = _list(_field(body, "items"), "items", MAX_LINES)
    if not items:
        raise BadRequest("items must list at least one requested item.")
    for i, raw in enumerate(items):
        line = _object(raw, f"items[{i}]")
        category = _enum(ItemCategory, _field(line, "category", f"items[{i}]"), f"items[{i}].category")
        if category in requested:
            raise BadRequest(f"items[{i}].category: {category.value} is listed twice.")
        requested[category] = _int(_field(line, "requested", f"items[{i}]"), f"items[{i}].requested", minimum=1)
        remaining[category] = _int(
            line.get("remaining", requested[category]), f"items[{i}].remaining", maximum=requested[category]
        )

    stock = {
        _enum(ItemCategory, key, "eligible_stock key"): _int(value, f"eligible_stock.{key}")
        for key, value in _object(body.get("eligible_stock", {}), "eligible_stock").items()
    }
    data = PriorityInput(
        urgency=urgency,
        people_affected=people,
        city=city,
        submitted_at=submitted_at,
        description=description,
        requested=requested,
        remaining=remaining,
        eligible_stock=stock,
        forecast=_forecast(body.get("forecast")),
    )
    as_of = _timestamp(body["as_of"], "as_of") if body.get("as_of") else None
    return analyse_priority(data, now=as_of)


def match(body: dict) -> dict:
    """Open needs + available stock -> recommendations.

    {"needs": [{"request_item_id", "request_id", "category", "remaining", "priority_score",
                "priority_level", "latitude", "longitude", "organization", "submitted_at"}],
     "lots": [{"donation_item_id", "donation_id", "category", "condition", "available",
               "latitude", "longitude", "city"}],
     "blocked_pairs": [[request_item_id, donation_item_id], ...]?}
    """
    needs, lots, blocked = _needs(body), _lots(body), _blocked(body)
    results = recommend(needs, lots, blocked)
    return {
        "engine": ENGINE_VERSION,
        "human_review": "required",
        "needs": [
            {
                "request_item_id": result.need.request_item_id,
                "request_id": result.need.request_id,
                "category": result.need.category.value,
                "label": CATEGORY_LABELS[result.need.category],
                "remaining": result.need.remaining,
                "recommended": sum(p.quantity for p in result.proposals),
                "unmet": result.unmet,
                "proposals": [asdict(p) for p in result.proposals],
                "excluded": result.excluded,
            }
            for result in results
        ],
    }


def parse(body: dict) -> dict:
    """{"text": str}: what an organization said or typed, in Hindi, Hinglish or English."""
    return parse_request(_text(_field(body, "text"), "text", min_length=3))


def watch(body: dict) -> dict:
    """Tonight's cold-wave appeals.

    {"today": "2026-12-19",
     "forecasts": {city: {"source": "live" | "demo", "nights": [{"date", "low_c"}]}},
     "needs": [...], "lots": [...], "blocked_pairs": [...]?   (as for /match)
     "requests": [{"request_id", "city", "people_affected"?}]}
    """
    today = _date(_field(body, "today"), "today")
    raw_forecasts = _object(_field(body, "forecasts"), "forecasts")
    if len(raw_forecasts) > MAX_CITIES:
        raise BadRequest(f"forecasts may hold at most {MAX_CITIES} cities.")
    forecasts = {}
    for city, raw in raw_forecasts.items():
        name = f"forecasts.{_text(city, 'a forecasts key', max_length=100)}"
        forecasts[city] = _forecast(_object(raw, name), name)

    requests = []
    for i, raw in enumerate(_list(_field(body, "requests"), "requests", MAX_RECORDS)):
        r, at = _object(raw, f"requests[{i}]"), f"requests[{i}]"
        people = r.get("people_affected")
        requests.append(
            RequestInfo(
                request_id=_int(_field(r, "request_id", at), f"{at}.request_id", minimum=1, maximum=2**31),
                city=_text(_field(r, "city", at), f"{at}.city", max_length=100),
                people_affected=None if people is None else _int(people, f"{at}.people_affected", minimum=1),
            )
        )
    _unique("requests", [r.request_id for r in requests])
    needs = _needs(body)
    known = {r.request_id for r in requests}
    if any(n.request_id not in known for n in needs):
        raise BadRequest("every need's request_id must be listed in requests.")
    return plan_appeals(forecasts, needs, _lots(body), requests, today, _blocked(body))


ROUTES = {
    ("GET", "health"): health,
    ("POST", "classify"): classify,
    ("POST", "priority"): priority,
    ("POST", "match"): match,
    ("POST", "parse-request"): parse,
    ("POST", "watch"): watch,
}


# --- Lambda plumbing ------------------------------------------------------------------


def _response(status: int, payload: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
        "body": json.dumps(payload, ensure_ascii=False),
    }


def _request(event: dict) -> tuple[str, str, dict]:
    """(method, route, body) from an HTTP API (payload 2.0) or REST API (1.0) proxy event."""
    http = event.get("requestContext", {}).get("http", {})
    method = (http.get("method") or event.get("httpMethod") or "").upper()
    path = event.get("rawPath") or event.get("path") or ""
    route = path.rstrip("/").rsplit("/", 1)[-1]  # ignore any stage prefix such as /Prod

    raw = event.get("body")
    if raw and event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    if not raw:
        return method, route, {}
    try:
        body = json.loads(raw)
    except json.JSONDecodeError:
        raise BadRequest("The request body must be valid JSON.") from None
    if not isinstance(body, dict):
        raise BadRequest("The request body must be a JSON object.")
    return method, route, body


def handler(event: dict, context=None) -> dict:
    started = time.perf_counter()
    method, route, status = "?", "?", 500
    try:
        method, route, body = _request(event or {})
        action = ROUTES.get((method, route))
        if action is None:
            known = any(r == route for _, r in ROUTES)
            status = 405 if known else 404
            return _response(status, {"error": "Method not allowed." if known else f"Unknown route: /{route}"})
        result = action(body)
        status = 200
        return _response(200, result)
    except BadRequest as error:
        status = 400
        return _response(400, {"error": str(error)})
    except Exception:  # never leak internals to the caller; the log has the traceback
        logger.exception("Unhandled error in %s /%s", method, route)
        return _response(500, {"error": "Internal error in the AI engine."})
    finally:
        # One structured line per request (CloudWatch-friendly); bodies are not logged.
        logger.info(
            json.dumps(
                {
                    "method": method,
                    "route": route,
                    "status": status,
                    "ms": round((time.perf_counter() - started) * 1000, 1),
                    "request_id": getattr(context, "aws_request_id", None),
                }
            )
        )
