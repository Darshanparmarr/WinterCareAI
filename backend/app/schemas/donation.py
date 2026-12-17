from typing import Any

from pydantic import BaseModel, Field, computed_field, field_validator

from app.core.locations import get_city
from app.core.enums import DistributionStatus, DonationStatus, ItemCategory, ItemCondition
from app.schemas.common import ORMModel, Text, UtcDatetime
from app.schemas.user import UserBrief


def canonical_city(value: str) -> str:
    city = get_city(value)
    if city is None:
        raise ValueError("Choose one of the supported cities.")
    return city.name


class DonationItemIn(BaseModel):
    category: ItemCategory
    condition: ItemCondition
    quantity: int = Field(ge=1, le=1000)


class DonationCreate(BaseModel):
    description: Text(5, 1000)
    pickup_city: str
    items: list[DonationItemIn] = Field(min_length=1, max_length=10)

    @field_validator("pickup_city")
    @classmethod
    def valid_city(cls, value: str) -> str:
        return canonical_city(value)

    @field_validator("items")
    @classmethod
    def unique_lines(cls, items: list[DonationItemIn]) -> list[DonationItemIn]:
        keys = [(item.category, item.condition) for item in items]
        if len(keys) != len(set(keys)):
            raise ValueError("Each item type and condition can appear only once - combine the quantities.")
        return items


class DonationItemOut(ORMModel):
    id: int
    category: ItemCategory
    condition: ItemCondition
    quantity: int
    quantity_allocated: int
    quantity_delivered: int
    quantity_available: int


class AllocationOut(BaseModel):
    """Where part of a donation is going (shown to the donor)."""

    id: int
    category: ItemCategory
    quantity: int
    status: DistributionStatus
    organization_name: str
    city: str
    delivered_at: UtcDatetime | None


class DonationOut(ORMModel):
    id: int
    description: str
    pickup_city: str
    status: DonationStatus
    rejection_reason: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime
    reviewed_at: UtcDatetime | None
    donor: UserBrief
    items: list[DonationItemOut]
    ai_classification: dict[str, Any] | None
    allocations: list[AllocationOut]

    @computed_field
    @property
    def total_quantity(self) -> int:
        return sum(item.quantity for item in self.items)


# --- Donor Warmth Journey (GET /api/donations/{id}/journey) ---------------------------


class JourneyColdOutlook(BaseModel):
    source: str = Field(description="live: Open-Meteo forecast; demo: the bundled demo scenario")
    level: str = Field(description="normal | watch | cold_wave | severe_cold_wave")
    label: str
    coldest_low_c: float | None


class JourneyWhy(BaseModel):
    """Why WinterCare AI matched the items here, as it saw it at the time."""

    score: float = Field(description="Match score, 0-100.")
    rank: int
    explanation: str
    priority_level: str | None = Field(description="The request's AI priority level when matched.")
    priority_summary: str | None
    cold_outlook: JourneyColdOutlook | None = Field(
        description="The request city's cold-wave outlook when matched; null without a forecast."
    )


class JourneyStep(BaseModel):
    key: str = Field(description="matched | approved | assigned | picked_up | delivered")
    label: str
    at: UtcDatetime | None = Field(description="When it happened; null if it has not happened yet.")


class JourneyRoute(BaseModel):
    """One allocation: part of the donation on its way to one request."""

    id: int
    category: ItemCategory
    label: str
    quantity: int
    status: DistributionStatus
    city: str
    organization_name: str
    request_title: str
    people_affected: int | None = Field(description="People the whole request serves, as the organization reported.")
    distance_km: float
    why: JourneyWhy | None
    steps: list[JourneyStep]


class JourneyTotals(BaseModel):
    pledged: int
    in_stock: int = Field(description="Approved and not yet allocated to a request.")
    waiting_for_pickup: int
    on_the_way: int
    delivered: int
    requests_reached: int = Field(description="Requests this donation has delivered to (that reported people affected).")
    people_reached: int = Field(description="People those requests serve, as their organizations reported.")
    cities: list[str]


class DonationJourneyOut(BaseModel):
    donation_id: int
    status: DonationStatus
    pickup_city: str
    pledged_at: UtcDatetime
    reviewed_at: UtcDatetime | None
    totals: JourneyTotals
    routes: list[JourneyRoute]
