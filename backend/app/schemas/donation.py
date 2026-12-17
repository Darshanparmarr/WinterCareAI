from typing import Any

from pydantic import BaseModel, Field, computed_field, field_validator

from app.core.locations import get_city
from app.models.enums import DistributionStatus, DonationStatus, ItemCategory, ItemCondition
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
