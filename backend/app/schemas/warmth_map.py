"""Response body of the Warmth Map (GET /api/public/warmth-map and GET /api/warmth-map)."""

from pydantic import BaseModel, Field

from app.schemas.common import UtcDatetime
from app.schemas.weather import Attribution


class MapWeather(BaseModel):
    mode: str
    source: str = Field(description="live | demo | typical (no forecast in use)")
    source_label: str
    note: str | None
    attribution: Attribution | None
    nights: int


class MapCity(BaseModel):
    city: str
    state: str
    latitude: float
    longitude: float
    hilly: bool
    level: str = Field(description="Cold-wave level shown: the forecast's, or the what-if's when colder_by > 0.")
    label: str
    forecast_level: str = Field(description="Cold-wave level from the forecast in use, without the what-if.")
    coldest_low_c: float | None
    summary: str
    open_requests: int = Field(description="Open requests in this city that still need items.")
    people_waiting: int = Field(description="People affected, as reported by those requests.")
    units_needed: int = Field(description="Items those requests still need (not yet allocated).")
    units_in_stock: int = Field(description="Approved, unallocated donated items picked up from this city.")
    units_delivered: int = Field(description="Items delivered to requests in this city.")
    units_on_the_way: int = Field(description="Items allocated to requests in this city, not yet delivered.")


class MapFlow(BaseModel):
    from_city: str = Field(description="Where the donated items are picked up.")
    to_city: str = Field(description="Where the request is.")
    status: str = Field(description="delivered | on_the_way | proposed (AI recommendation awaiting an admin; admins only)")
    units: int
    categories: list[str]


class MapTotals(BaseModel):
    units_delivered: int
    units_on_the_way: int
    open_requests: int
    people_waiting: int
    units_needed: int
    units_in_stock: int
    cities_in_cold_wave: int
    cities_on_watch: int
    cities_active: int


class WhatIfPriority(BaseModel):
    request_id: int
    title: str
    city: str
    organization: str
    score_now: float
    level_now: str = Field(description="AI priority level with the forecast in use: critical | high | medium | low.")
    rank_now: int = Field(description="Place in AI matching's order with the forecast in use.")
    score_what_if: float
    level_what_if: str = Field(description="AI priority level under the what-if cold snap.")
    rank_what_if: int = Field(description="Place in AI matching's order under the what-if cold snap.")


class WarmthMapOut(BaseModel):
    generated_at: UtcDatetime
    weather: MapWeather
    colder_by: float = Field(description="What-if: degrees colder than the forecast (0: none). Admins only.")
    cities: list[MapCity] = Field(description="Most severe first, then most needed.")
    flows: list[MapFlow]
    totals: MapTotals
    what_if: list[WhatIfPriority] | None = Field(description="Admins, when colder_by > 0: open requests re-scored.")
