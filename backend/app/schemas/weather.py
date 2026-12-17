"""Response body of the Cold-Wave Radar (GET /api/weather/cold-outlook)."""

from datetime import date

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime


class NightOut(BaseModel):
    date: date
    low_c: float = Field(description="Forecast minimum temperature at 2 m, °C.")
    departure_c: float = Field(description="Difference from the city's typical January low, °C.")
    level: str = Field(description="normal | cold_wave | severe_cold_wave: IMD's criteria for this night alone.")


class ColdestNight(BaseModel):
    date: date
    low_c: float
    departure_c: float


class Spell(BaseModel):
    start: date
    end: date
    nights: int
    low_c: float


class CityOutlook(BaseModel):
    city: str
    state: str
    hilly: bool = Field(description="At or above 1,000 m, where IMD's hilly-region threshold applies.")
    normal_low_c: float = Field(description="Typical January night-time low, the reference for departures.")
    source: str = Field(description="live | demo | typical (no forecast)")
    level: str = Field(description="normal | watch | cold_wave | severe_cold_wave")
    label: str
    nights: list[NightOut]
    coldest: ColdestNight | None
    spell: Spell | None = Field(description="The cold-wave spell, or the single night of a watch.")
    summary: str


class Link(BaseModel):
    text: str
    url: str


class Attribution(Link):
    license: str
    license_url: str


class ColdOutlookOut(BaseModel):
    mode: str = Field(description="The WEATHER setting: live | demo | off")
    source: str = Field(description="Where the forecasts came from: live | demo | typical (none in use)")
    source_label: str
    fetched_at: UtcDatetime | None = Field(description="When the live forecast was fetched.")
    note: str | None = Field(description="Why the live forecast is not in use, when it failed.")
    nights: int = Field(description="Nights in the forecast window.")
    attribution: Attribution | None = Field(description="Credit to show with live forecast data.")
    criteria: Link
    counts: dict[str, int] = Field(description="Number of cities at each level.")
    cities: list[CityOutlook] = Field(description="Most severe first, then coldest first.")
