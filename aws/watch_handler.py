"""The nightly cold-wave watch: a scheduled AWS Lambda function (ColdWaveWatchFunction).

EventBridge Scheduler invokes it every evening at 18:00 IST (template.yaml). Each run:

1. reads tonight's input from the WinterCare backend, GET {WINTERCARE_API_URL}/api/internal/watch-input:
   every city's night-time forecast, the open needs and the available stock;
2. runs the engine's cold-wave watch (app/ai/appeals.py, through the /watch route of
   app/ai/lambda_handler.py) here, in the function: IMD's criteria find the cities at risk,
   the matcher runs in memory, and what it cannot cover becomes an appeal in English and Hindi;
3. posts the report back, POST {WINTERCARE_API_URL}/api/internal/watch-report. The backend
   checks it and shows the appeals on the landing page and the donor and admin dashboards.

Both backend calls send WATCH_TOKEN. The watch reads and raises appeals; it never allocates.
A failed run raises, so the scheduler's retry policy and the function's error metric see it.

Standard library only, like the engine. Built and run locally with the AWS SAM CLI
(`sam local invoke ColdWaveWatchFunction`, aws/README.md); this project does not deploy it.
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request

from app.ai import ENGINE_VERSION
from app.ai.lambda_handler import BadRequest, watch

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TIMEOUT_SECONDS = 10


class WatchFailed(Exception):
    """The watch could not run; the message says why."""


def _config() -> tuple[str, str]:
    url = os.environ.get("WINTERCARE_API_URL", "").strip().rstrip("/")
    token = os.environ.get("WATCH_TOKEN", "").strip()
    if not url.startswith(("http://", "https://")):
        raise WatchFailed("WINTERCARE_API_URL is not set to the backend's address")
    if len(token) < 32:
        raise WatchFailed("WATCH_TOKEN is not set; use the same value as the backend's WATCH_TOKEN (32+ characters)")
    return url, token


def _call(method: str, url: str, token: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "WinterCare-AI/0.1 (cold-wave watch)",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8")).get("detail")
        except (ValueError, AttributeError):
            detail = None
        raise WatchFailed(f"{method} {url} answered HTTP {error.code}" + (f": {detail}" if detail else "")) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise WatchFailed(f"the backend is not reachable at {url}") from None
    except ValueError:
        raise WatchFailed(f"{method} {url} returned invalid JSON") from None
    if not isinstance(body, dict):
        raise WatchFailed(f"{method} {url} returned an unexpected response")
    return body


def handler(event, context=None) -> dict:
    started = time.perf_counter()
    try:
        base, token = _config()
        data = _call("GET", f"{base}/api/internal/watch-input", token)
        try:
            report = watch(data)
        except BadRequest as error:
            raise WatchFailed(f"the backend's watch input is not valid: {error}") from None
        stored = _call("POST", f"{base}/api/internal/watch-report", token, report)
    except WatchFailed as error:
        logger.error(json.dumps({"watch": "failed", "error": str(error), "request_id": getattr(context, "aws_request_id", None)}))
        raise

    result = {
        "status": "ok",
        "engine": ENGINE_VERSION,
        "for_date": report["for_date"],
        "summary": report["summary"],
        "cities_at_risk": report["cities_at_risk"],
        "appeals": [f"{appeal['city']}: {appeal['short_total']} items short" for appeal in report["appeals"]],
        "watch_id": stored.get("id"),
        "ms": round((time.perf_counter() - started) * 1000, 1),
    }
    # One structured line per run (CloudWatch-friendly): city-level numbers only.
    logger.info(json.dumps({"watch": "ok", **result, "request_id": getattr(context, "aws_request_id", None)}, ensure_ascii=False))
    return result
