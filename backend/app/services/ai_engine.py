"""Where the AI engine runs: in this process, or as the AWS Lambda function (run locally by SAM).

With AI_ENGINE=lambda, matching, the donation-form classifier, the request parser and the
admin's "Run the watch now" call the Lambda's HTTP API
(`sam local start-api`, see aws/README.md). The Lambda runs the same engine code, so the
results are the same; the point is the deployment model. If the Lambda cannot be used (not
running, timeout, error, a different engine version, or a response that does not add up),
the backend falls back to the in-process engine and reports why. The optional Lambda can
never stop matching from working.

The Lambda only recommends. Its proposals are checked here before use, and approving one
still goes through the database's conditional updates like any other recommendation.
"""

import json
import logging
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from pydantic import ValidationError

from app.ai import ENGINE_VERSION
from app.ai.appeals import RequestInfo, plan_appeals
from app.ai.classifier import classify_donation
from app.ai.coldwave import Forecast
from app.ai.matching import Lot, Need, NeedResult, Proposal, recommend
from app.ai.request_parser import parse_request
from app.core.config import get_settings
from app.core.locations import get_city
from app.schemas.watch import WatchReport

logger = logging.getLogger(__name__)

LOCAL = "local"
LAMBDA = "aws-lambda"
_CLASSIFICATION_KEYS = {"engine", "items", "overall_condition", "warnings", "checks", "status", "confidence", "summary"}
_DRAFT_KEYS = {"engine", "language", "items", "people_affected", "urgency", "city", "title", "summary_en", "notes", "status"}


class EngineUnavailable(Exception):
    """The Lambda could not be used; the message says why (shown to the admin)."""


@dataclass(frozen=True)
class EngineRun:
    """Which runtime produced a result, and why it fell back if it did."""

    runtime: str  # LOCAL or LAMBDA
    note: str | None = None

    def as_dict(self) -> dict:
        return {"runtime": self.runtime, "note": self.note}


def lambda_enabled() -> bool:
    return get_settings().ai_engine == "lambda"


def _call(method: str, path: str, payload: dict | None = None, *, timeout: float | None = None) -> dict:
    settings = get_settings()
    url = settings.ai_lambda_url.rstrip("/") + path
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout or settings.ai_lambda_timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise EngineUnavailable(f"the Lambda answered HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise EngineUnavailable(f"the Lambda API is not reachable at {settings.ai_lambda_url}") from None
    except ValueError:
        raise EngineUnavailable("the Lambda returned invalid JSON") from None
    if not isinstance(body, dict):
        raise EngineUnavailable("the Lambda returned an unexpected response")
    if body.get("engine") != ENGINE_VERSION:
        raise EngineUnavailable(
            f"the Lambda runs engine {body.get('engine')!r}, the backend {ENGINE_VERSION!r} "
            "(re-run aws/stage_engine.py and sam build)"
        )
    return body


def _fallback(task: str, error: EngineUnavailable) -> EngineRun:
    logger.warning("AI engine: %s fell back to the in-process engine because %s", task, error)
    return EngineRun(LOCAL, f"AWS Lambda was not used because {error}. The built-in engine produced this result.")


# --- Status ---------------------------------------------------------------------------


def status() -> dict:
    """Configured mode and, in Lambda mode, whether the Lambda answers right now."""
    settings = get_settings()
    if not lambda_enabled():
        return {"mode": LOCAL, "engine": ENGINE_VERSION, "lambda_url": None, "lambda_reachable": None, "detail": None}
    try:
        _call("GET", "/health", timeout=min(settings.ai_lambda_timeout_seconds, 5))
        reachable, detail = True, None
    except EngineUnavailable as error:
        reachable, detail = False, f"Matching will use the built-in engine: {error}."
    return {"mode": LAMBDA, "engine": ENGINE_VERSION, "lambda_url": settings.ai_lambda_url, "lambda_reachable": reachable, "detail": detail}


# --- Matching -------------------------------------------------------------------------


def _match_payload(needs: list[Need], lots: list[Lot], blocked: frozenset[tuple[int, int]]) -> dict:
    return {
        "needs": [
            {
                "request_item_id": n.request_item_id,
                "request_id": n.request_id,
                "category": n.category.value,
                "remaining": n.remaining,
                "priority_score": n.priority_score,
                "priority_level": n.priority_level,
                "latitude": n.latitude,
                "longitude": n.longitude,
                "organization": n.organization,
                "submitted_at": n.submitted_at.isoformat(),
            }
            for n in needs
        ],
        "lots": [
            {
                "donation_item_id": lot.donation_item_id,
                "donation_id": lot.donation_id,
                "category": lot.category.value,
                "condition": lot.condition.value,
                "available": lot.available,
                "latitude": lot.latitude,
                "longitude": lot.longitude,
                "city": lot.city,
            }
            for lot in lots
        ],
        "blocked_pairs": [list(pair) for pair in sorted(blocked)],
    }


def _parse_match(body: dict, needs: list[Need], lots: list[Lot], blocked: frozenset[tuple[int, int]]) -> list[NeedResult]:
    """Rebuild the engine's result objects, checking that the proposals are possible at all."""
    need_by_id = {n.request_item_id: n for n in needs}
    lot_by_id = {lot.donation_item_id: lot for lot in lots}
    try:
        rows = body["needs"]
        if sorted(row["request_item_id"] for row in rows) != sorted(need_by_id):
            raise EngineUnavailable("the Lambda's result does not cover the requested needs")
        used: Counter[int] = Counter()
        results = []
        for row in rows:
            need = need_by_id[row["request_item_id"]]
            proposals = [Proposal(**p) for p in row["proposals"]]
            for p in proposals:
                lot = lot_by_id.get(p.donation_item_id)
                if (
                    lot is None
                    or p.request_item_id != need.request_item_id
                    or lot.donation_id != p.donation_id
                    or lot.category != need.category
                    or not isinstance(p.quantity, int)
                    or p.quantity <= 0
                    or (need.request_item_id, lot.donation_item_id) in blocked
                ):
                    raise EngineUnavailable("the Lambda proposed an allocation that is not possible")
                used[lot.donation_item_id] += p.quantity
            if sum(p.quantity for p in proposals) > need.remaining or not isinstance(row["excluded"], list):
                raise EngineUnavailable("the Lambda proposed more than the request needs")
            results.append(NeedResult(need, proposals, int(row["unmet"]), row["excluded"]))
        if any(quantity > lot_by_id[item_id].available for item_id, quantity in used.items()):
            raise EngineUnavailable("the Lambda proposed more stock than is available")
        return results
    except (KeyError, TypeError, ValueError):
        raise EngineUnavailable("the Lambda returned an unexpected response") from None


def recommend_matches(
    needs: list[Need], lots: list[Lot], blocked: frozenset[tuple[int, int]]
) -> tuple[list[NeedResult], EngineRun]:
    if not lambda_enabled():
        return recommend(needs, lots, blocked), EngineRun(LOCAL)
    try:
        body = _call("POST", "/match", _match_payload(needs, lots, blocked))
        return _parse_match(body, needs, lots, blocked), EngineRun(LAMBDA)
    except EngineUnavailable as error:
        return recommend(needs, lots, blocked), _fallback("matching", error)


# --- Classification -------------------------------------------------------------------


def classify_description(description: str) -> tuple[dict, EngineRun]:
    """Preview classification for the donation form (nothing is stored)."""
    if not lambda_enabled():
        return classify_donation(description), EngineRun(LOCAL)
    try:
        body = _call("POST", "/classify", {"description": description})
        if not _CLASSIFICATION_KEYS <= body.keys():
            raise EngineUnavailable("the Lambda returned an unexpected response")
        return body, EngineRun(LAMBDA)
    except EngineUnavailable as error:
        return classify_donation(description), _fallback("classification", error)


# --- Request parser (Bol ke bataiye) --------------------------------------------------


def draft_request(text: str) -> tuple[dict, EngineRun]:
    """Draft the request form from what an organization said or typed (nothing is stored)."""
    if not lambda_enabled():
        return parse_request(text), EngineRun(LOCAL)
    try:
        body = _call("POST", "/parse-request", {"text": text})
        if not _DRAFT_KEYS <= body.keys():
            raise EngineUnavailable("the Lambda returned an unexpected response")
        return body, EngineRun(LAMBDA)
    except EngineUnavailable as error:
        return parse_request(text), _fallback("the request parser", error)


# --- Cold-wave watch (early warning and appeals) --------------------------------------


@dataclass(frozen=True)
class WatchInput:
    """Everything the watch reads: every city's forecast, open needs and available stock."""

    today: date
    forecasts: dict[str, Forecast]
    needs: list[Need]
    lots: list[Lot]
    requests: list[RequestInfo]
    blocked: frozenset[tuple[int, int]] = field(default_factory=frozenset)


def watch_payload(data: WatchInput) -> dict:
    """The body of the Lambda's POST /watch, also served to the scheduled function."""
    return {
        "today": data.today.isoformat(),
        "forecasts": {
            city: {
                "source": forecast.source,
                "nights": [{"date": night.date.isoformat(), "low_c": night.low_c} for night in forecast.nights],
            }
            for city, forecast in data.forecasts.items()
        },
        **_match_payload(data.needs, data.lots, data.blocked),
        "requests": [
            {"request_id": r.request_id, "city": r.city, "people_affected": r.people_affected} for r in data.requests
        ],
    }


def check_watch_report(body) -> dict:
    """The watch's report, checked before it is stored or shown; EngineUnavailable if it does not add up."""
    try:
        report = WatchReport.model_validate(body)
    except ValidationError:
        raise EngineUnavailable("the watch report does not have the expected shape") from None
    if report.engine != ENGINE_VERSION:
        raise EngineUnavailable(
            f"the watch report comes from engine {report.engine!r}, the backend runs {ENGINE_VERSION!r} "
            "(re-run aws/stage_engine.py and sam build)"
        )
    rows = [*report.appeals, *report.covered, *report.no_requests]
    if any(get_city(row.city) is None for row in rows) or len({row.city for row in rows}) != len(rows):
        raise EngineUnavailable("the watch report lists an unknown city, or a city twice")
    if report.cities_at_risk != len(rows):
        raise EngineUnavailable("the watch report's city count does not add up")
    return report.model_dump(mode="json")


def plan_watch(data: WatchInput) -> tuple[dict, EngineRun]:
    """Tonight's appeals (nothing is stored here, and nothing is ever allocated)."""

    def local() -> dict:
        return check_watch_report(plan_appeals(data.forecasts, data.needs, data.lots, data.requests, data.today, data.blocked))

    if not lambda_enabled():
        return local(), EngineRun(LOCAL)
    try:
        return check_watch_report(_call("POST", "/watch", watch_payload(data))), EngineRun(LAMBDA)
    except EngineUnavailable as error:
        return local(), _fallback("the cold-wave watch", error)
