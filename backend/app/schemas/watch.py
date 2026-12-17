"""The cold-wave watch: its report (from the engine, app/ai/appeals.py) and the appeals API."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.core.enums import ItemCategory
from app.schemas.common import UtcDatetime

Level = Literal["watch", "cold_wave", "severe_cold_wave"]


class AppealItem(BaseModel):
    category: ItemCategory
    label: str = Field(max_length=100)
    short: int = Field(ge=1, description="Items that current stock cannot cover.")
    needed: int = Field(ge=1, description="Items the city's open requests still need.")


class CityRisk(BaseModel):
    city: str = Field(max_length=100)
    state: str = Field(max_length=100)
    level: Level
    label: str = Field(max_length=100)
    starts: date
    ends: date
    nights_away: int = Field(ge=0, le=16, description="0: the cold arrives tonight.")
    coldest_low_c: float = Field(ge=-90, le=60)


class CoveredCity(CityRisk):
    needed_total: int = Field(ge=1)


class Appeal(CityRisk):
    rank: int = Field(ge=1)
    items: list[AppealItem] = Field(min_length=1, max_length=20)
    short_total: int = Field(ge=1)
    needed_total: int = Field(ge=1)
    people: int = Field(ge=0, description="People affected, as reported by the requests still short.")
    requests: int = Field(ge=1, description="Open requests still short of items.")
    message_en: str = Field(max_length=1000)
    message_hi: str = Field(max_length=1000)


class WatchReport(BaseModel):
    """What the engine returns; checked before it is stored, whoever ran it."""

    engine: str = Field(max_length=32)
    for_date: date
    forecast_source: str | None = Field(default=None, max_length=32)
    cities_at_risk: int = Field(ge=0, le=100)
    summary: str = Field(max_length=1000)
    appeals: list[Appeal] = Field(max_length=100)
    covered: list[CoveredCity] = Field(max_length=100)
    no_requests: list[CityRisk] = Field(max_length=100)


class WatchRun(BaseModel):
    trigger: str = Field(description="schedule (the nightly Lambda) | admin | seed")
    runtime: str = Field(description="aws-lambda | local")
    ran_at: UtcDatetime
    for_date: date
    stale: bool = Field(description="The newest run is more than 30 hours old.")


class AdminWatchRun(WatchRun):
    id: int
    engine: str
    note: str | None = Field(description="Why the Lambda was not used, if it was not.")
    run_by: str | None


class AppealsOut(BaseModel):
    """GET /api/public/appeals: the newest watch's appeals. Public: city-level numbers only."""

    run: WatchRun | None = Field(description="None until the watch has run once.")
    forecast_source: str | None
    summary: str | None
    appeals: list[Appeal]


class WatchSchedule(BaseModel):
    expression: str
    timezone: str
    description: str
    token_configured: bool = Field(description="WATCH_TOKEN is set, so the scheduled function can report.")


class WatchReportOut(BaseModel):
    """GET /api/appeals/report and POST /api/appeals/run (admins)."""

    run: AdminWatchRun | None
    forecast_source: str | None
    summary: str | None
    cities_at_risk: int
    appeals: list[Appeal]
    covered: list[CoveredCity] = Field(description="Cities at risk whose open needs current stock can cover.")
    no_requests: list[CityRisk] = Field(description="Cities at risk with no open request.")
    schedule: WatchSchedule


class WatchReportReceived(BaseModel):
    id: int
    for_date: date
    appeals: int
