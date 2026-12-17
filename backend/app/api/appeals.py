import hmac
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import AdminUser, DbSession, SettingsDep
from app.core.enums import WatchTrigger
from app.schemas.watch import AppealsOut, WatchReportOut, WatchReportReceived
from app.services import watch as service

router = APIRouter(tags=["cold-wave watch"])

_bearer = HTTPBearer(auto_error=False)


def require_watch_token(
    settings: SettingsDep, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> None:
    """The scheduled function's token. Without WATCH_TOKEN configured these endpoints do not exist."""
    if not settings.watch_token:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    if credentials is None or not hmac.compare_digest(credentials.credentials.encode(), settings.watch_token.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid watch token.", headers={"WWW-Authenticate": "Bearer"})


WatchToken = Annotated[None, Depends(require_watch_token)]


@router.get("/public/appeals", response_model=AppealsOut)
def public_appeals(db: DbSession):
    """Tonight's warmth appeals from the newest run of the cold-wave watch: for each city at
    risk of a cold wave, what current stock cannot cover, in English and Hindi.
    Public: city-level numbers, no names or contact details."""
    return service.public_appeals(db)


@router.get("/appeals/report", response_model=WatchReportOut)
def watch_report(db: DbSession, settings: SettingsDep, _admin: AdminUser):
    """The newest watch's full report: appeals, cities at risk whose needs stock can cover,
    cities at risk with no open request, and how the watch ran."""
    return service.watch_report(db, settings)


@router.post("/appeals/run", response_model=WatchReportOut)
def run_watch(db: DbSession, settings: SettingsDep, admin: AdminUser):
    """Run the cold-wave watch now (with AI_ENGINE=lambda, on the engine Lambda). It reads
    and raises appeals; it never allocates anything."""
    service.run_watch(db, WatchTrigger.ADMIN, admin)
    return service.watch_report(db, settings)


@router.get("/internal/watch-input")
def watch_input(db: DbSession, _token: WatchToken) -> dict[str, Any]:
    """For the scheduled watch function (aws/watch_handler.py): the body of the engine's
    /watch route. Holds organization names and request locations, so it needs WATCH_TOKEN."""
    return service.watch_input(db)


@router.post("/internal/watch-report", response_model=WatchReportReceived, status_code=status.HTTP_201_CREATED)
def watch_report_received(db: DbSession, _token: WatchToken, report: Annotated[dict[str, Any], Body()]):
    """From the scheduled watch function: tonight's report, checked before it is stored."""
    watch = service.receive_report(db, report)
    return {"id": watch.id, "for_date": watch.for_date, "appeals": len(watch.report["appeals"])}
