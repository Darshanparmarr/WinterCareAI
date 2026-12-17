from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.models.enums import ItemCategory, RequestStatus, Urgency
from app.schemas.common import ORMModel, Text, UtcDatetime
from app.schemas.donation import canonical_city
from app.schemas.user import OrganizationSummary


class RequestItemIn(BaseModel):
    category: ItemCategory
    quantity: int = Field(ge=1, le=5000)


class RequestCreate(BaseModel):
    title: Text(3, 120)
    description: Text(10, 1000)
    city: str | None = Field(default=None, description="Defaults to the organization's city.")
    urgency: Urgency
    people_affected: int | None = Field(default=None, ge=1, le=100_000)
    items: list[RequestItemIn] = Field(min_length=1, max_length=10)

    @field_validator("city")
    @classmethod
    def valid_city(cls, value: str | None) -> str | None:
        return canonical_city(value) if value else None

    @field_validator("items")
    @classmethod
    def unique_categories(cls, items: list[RequestItemIn]) -> list[RequestItemIn]:
        categories = [item.category for item in items]
        if len(categories) != len(set(categories)):
            raise ValueError("Each item type can appear only once - combine the quantities.")
        return items


class RequestItemOut(ORMModel):
    id: int
    category: ItemCategory
    quantity_requested: int
    quantity_allocated: int
    quantity_fulfilled: int
    quantity_remaining: int


class ReliefRequestOut(ORMModel):
    id: int
    title: str
    description: str
    city: str
    urgency: Urgency
    people_affected: int | None
    status: RequestStatus
    rejection_reason: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime
    reviewed_at: UtcDatetime | None
    organization: OrganizationSummary
    items: list[RequestItemOut]
    ai_priority_score: float | None
    ai_priority_level: str | None
    ai_priority_factors: dict[str, Any] | None
    ai_match_summary: dict[str, Any] | None
    ai_matched_at: UtcDatetime | None
