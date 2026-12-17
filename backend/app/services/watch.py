"""The cold-wave watch: early warning, and warmth appeals to donors.

The engine (app/ai/appeals.py) reads every city's forecast with IMD's criteria, runs the matcher
in memory over open needs and available stock, and turns whatever a city at risk will still be
short of into an appeal, in English and Hindi. It reads; it never allocates.

Where the watch runs:
- Every evening at 18:00 IST, as the scheduled AWS Lambda function ColdWaveWatchFunction
  (aws/watch_handler.py; run locally with `sam local invoke`, not deployed). The function reads
  its input from GET /api/internal/watch-input and posts its report to
  POST /api/internal/watch-report, sending WATCH_TOKEN. Without WATCH_TOKEN both are switched off.
- When an administrator presses "Run the watch now": in this process, or with AI_ENGINE=lambda
  through the engine Lambda's POST /watch (falling back to the in-process engine).
- Once in the demo seed.

Every run is stored; donors, the landing page and admins see the newest one.
"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ai.appeals import RequestInfo
from app.ai.priority import analyse_priority
from app.core.enums import WatchTrigger
from app.database.base import utcnow
from app.models import ColdWaveWatch, User
from app.services import ai_engine, matching, weather
from app.services.ai_analysis import as_utc, eligible_stock, matchable_items, priority_input
from app.services.errors import DomainError

STALE_AFTER = timedelta(hours=30)
SCHEDULE = {
    "expression": "cron(0 18 * * ? *)",
    "timezone": "Asia/Kolkata",
    "description": "Every evening at 18:00 IST, before the night's cold sets in.",
}


def gather(db: Session) -> ai_engine.WatchInput:
    """What AI matching would see now: open needs (with priorities re-computed in memory from
    the current forecast, nothing saved), available stock, rejected pairings and the forecast."""
    outlook = weather.get_outlook()
    items = matchable_items(db)
    stock = eligible_stock(items)
    requests = matching.open_requests(db)
    priorities = {}
    for request in requests:
        analysis = analyse_priority(priority_input(request, stock, outlook.forecast_for(request.city)))
        priorities[request.id] = (analysis["score"], analysis["level"])
    return ai_engine.WatchInput(
        today=weather.today_ist(),
        forecasts=outlook.forecasts,
        needs=matching.needs_of(requests, priorities),
        lots=matching.lots_of(items),
        requests=[RequestInfo(request.id, request.city, request.people_affected) for request in requests],
        blocked=matching.rejected_pairs(db),
    )


def watch_input(db: Session) -> dict:
    """The scheduled function's input (GET /api/internal/watch-input)."""
    return ai_engine.watch_payload(gather(db))


def _store(db: Session, report: dict, trigger: WatchTrigger, engine: ai_engine.EngineRun, user: User | None) -> ColdWaveWatch:
    watch = ColdWaveWatch(
        trigger=trigger,
        runtime=engine.runtime,
        note=engine.note,
        engine=report["engine"],
        for_date=date.fromisoformat(report["for_date"]),
        report=report,
        run_by=user,
    )
    db.add(watch)
    db.commit()
    return watch


def run_watch(db: Session, trigger: WatchTrigger, user: User | None = None) -> ColdWaveWatch:
    """Run the watch now (an admin, or the seed). The engine call happens before any write."""
    report, engine = ai_engine.plan_watch(gather(db))
    return _store(db, report, trigger, engine, user)


def receive_report(db: Session, body) -> ColdWaveWatch:
    """Store the scheduled function's report (POST /api/internal/watch-report), once checked."""
    try:
        report = ai_engine.check_watch_report(body)
    except ai_engine.EngineUnavailable as error:
        raise DomainError(f"Report not stored: {error}.") from None
    return _store(db, report, WatchTrigger.SCHEDULE, ai_engine.EngineRun(ai_engine.LAMBDA), None)


def latest(db: Session) -> ColdWaveWatch | None:
    return db.scalar(
        select(ColdWaveWatch).options(joinedload(ColdWaveWatch.run_by)).order_by(ColdWaveWatch.id.desc()).limit(1)
    )


def _run(watch: ColdWaveWatch) -> dict:
    ran_at = as_utc(watch.created_at)
    return {
        "trigger": watch.trigger.value,
        "runtime": watch.runtime,
        "ran_at": ran_at,
        "for_date": watch.for_date,
        "stale": utcnow() - ran_at > STALE_AFTER,
    }


def public_appeals(db: Session) -> dict:
    """The newest watch's appeals, for the landing page and donors."""
    watch = latest(db)
    if watch is None:
        return {"run": None, "forecast_source": None, "summary": None, "appeals": []}
    report = watch.report
    return {
        "run": _run(watch),
        "forecast_source": report["forecast_source"],
        "summary": report["summary"],
        "appeals": report["appeals"],
    }


def watch_report(db: Session, settings) -> dict:
    """The newest watch's full report, for admins."""
    watch = latest(db)
    schedule = {**SCHEDULE, "token_configured": bool(settings.watch_token)}
    if watch is None:
        return {
            "run": None,
            "forecast_source": None,
            "summary": None,
            "cities_at_risk": 0,
            "appeals": [],
            "covered": [],
            "no_requests": [],
            "schedule": schedule,
        }
    report = watch.report
    return {
        "run": {
            **_run(watch),
            "id": watch.id,
            "engine": watch.engine,
            "note": watch.note,
            "run_by": watch.run_by.full_name if watch.run_by else None,
        },
        "forecast_source": report["forecast_source"],
        "summary": report["summary"],
        "cities_at_risk": report["cities_at_risk"],
        "appeals": report["appeals"],
        "covered": report["covered"],
        "no_requests": report["no_requests"],
        "schedule": schedule,
    }
