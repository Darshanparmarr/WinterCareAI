"""Connects the AI engine to the database: donation classification and request priority."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ai.classifier import classify_donation
from app.ai.coldwave import Forecast
from app.ai.policy import condition_problem
from app.ai.priority import PriorityInput, analyse_priority
from app.database.base import utcnow
from app.models import Donation, DonationItem, ReliefRequest
from app.core.enums import DonationStatus, ItemCategory

# Donations whose unallocated items can still be matched to requests.
MATCHABLE_DONATION_STATUSES = (DonationStatus.APPROVED, DonationStatus.ASSIGNED)


def as_utc(value: datetime | None) -> datetime:
    """SQLite returns naive datetimes (stored in UTC); new objects carry tz-aware ones."""
    if value is None:
        return utcnow()
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


def matchable_items(db: Session) -> list[DonationItem]:
    """Donation items with unallocated stock, from approved (or partly assigned) donations."""
    return list(
        db.scalars(
            select(DonationItem)
            .join(Donation)
            .where(
                Donation.status.in_(MATCHABLE_DONATION_STATUSES),
                DonationItem.quantity > DonationItem.quantity_allocated,
            )
            .options(joinedload(DonationItem.donation))
            .order_by(DonationItem.id)
            .execution_options(populate_existing=True)
        )
    )


def eligible_stock(items: list[DonationItem]) -> dict[ItemCategory, int]:
    """Available quantity per category, counting only stock the condition rules allow."""
    stock: dict[ItemCategory, int] = {}
    for item in items:
        if condition_problem(item.category, item.condition) is None:
            stock[item.category] = stock.get(item.category, 0) + item.quantity_available
    return stock


def classify(donation: Donation) -> None:
    """Classify the description and compare it with the donor's item lines."""
    donation.ai_classification = classify_donation(
        donation.description, [(item.category, item.condition, item.quantity) for item in donation.items]
    )


def priority_input(request: ReliefRequest, stock: dict[ItemCategory, int], forecast: Forecast | None) -> PriorityInput:
    return PriorityInput(
        urgency=request.urgency,
        people_affected=request.people_affected,
        city=request.city,
        submitted_at=as_utc(request.created_at),
        description=request.description,
        requested={item.category: item.quantity_requested for item in request.items},
        remaining={item.category: item.quantity_remaining for item in request.items},
        eligible_stock=stock,
        forecast=forecast,
    )


def refresh_priority(request: ReliefRequest, stock: dict[ItemCategory, int], forecast: Forecast | None) -> None:
    """(Re)compute the AI priority analysis from current needs, stock and the city's forecast
    (from app/services/weather.py; None when no forecast is in use)."""
    result = analyse_priority(priority_input(request, stock, forecast))
    request.ai_priority_score = result["score"]
    request.ai_priority_level = result["level"]
    request.ai_priority_factors = result
