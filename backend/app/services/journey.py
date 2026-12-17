"""Donor Warmth Journey: where a donation went, step by step, and why it went there.

GET /api/donations/{id}/journey (the donor who made it, or an admin). For each allocation of
the donation: the request it serves (organization, city, title, people), the AI match and the
context it was made in (priority, the city's cold-wave outlook), and the steps so far.

Privacy: no volunteer names and no contact details. Donors already see the organization's
name and city; a request's title and the number of people it serves are what an organization
publishes for matching. Cancelled allocations are left out: their stock went back to
inventory, and the donation is shown as still in stock.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.geo import distance_km
from app.core.enums import CATEGORY_LABELS, AssignmentStatus, DistributionStatus, UserRole
from app.models import DistributionRecord, Donation, DonationItem, ReliefRequest, RequestItem, User
from app.services.ai_analysis import MATCHABLE_DONATION_STATUSES
from app.services.errors import NotFoundError
from app.services.fulfilment import current_assignment

_GONE = (AssignmentStatus.DECLINED, AssignmentStatus.CANCELLED)


def _load(db: Session, donation_id: int) -> Donation | None:
    return (
        db.scalars(
            select(Donation)
            .where(Donation.id == donation_id)
            .options(
                selectinload(Donation.items)
                .selectinload(DonationItem.distributions)
                .options(
                    joinedload(DistributionRecord.request_item)
                    .joinedload(RequestItem.request)
                    .joinedload(ReliefRequest.organization),
                    joinedload(DistributionRecord.recommendation),
                    selectinload(DistributionRecord.assignments),
                )
            )
            .execution_options(populate_existing=True)
        )
        .unique()
        .one_or_none()
    )


def _steps(record: DistributionRecord, pickup_city: str) -> list[dict]:
    """The allocation's steps, done (with a time) or still to come (time None)."""
    request = record.request_item.request
    assignment = current_assignment(record)
    if assignment is not None and assignment.status in _GONE:  # declined: waiting for someone else
        assignment = None
    steps = []
    if record.recommendation is not None:
        steps.append(("matched", "Matched by WinterCare AI", record.recommendation.created_at))
    steps += [
        ("approved", "Match approved by a WinterCare administrator", record.created_at),
        ("assigned", "Volunteer assigned", assignment.created_at if assignment else None),
        ("picked_up", f"Picked up in {pickup_city}", assignment.picked_up_at if assignment else None),
        ("delivered", f"Delivered to {request.organization.name} in {request.city}", record.delivered_at),
    ]
    return [{"key": key, "label": label, "at": at} for key, label, at in steps]


def _why(record: DistributionRecord) -> dict | None:
    rec = record.recommendation
    if rec is None:
        return None
    context = rec.factors.get("context") or {}  # recommendations made before the journey existed have none
    return {
        "score": rec.score,
        "rank": rec.rank,
        "explanation": rec.explanation,
        "priority_level": context.get("priority_level"),
        "priority_summary": context.get("priority_summary"),
        "cold_outlook": context.get("cold_outlook"),
    }


def _route(record: DistributionRecord, donation: Donation) -> dict:
    request = record.request_item.request
    category = record.donation_item.category
    return {
        "id": record.id,
        "category": category,
        "label": CATEGORY_LABELS[category],
        "quantity": record.quantity,
        "status": record.status,
        "city": request.city,
        "organization_name": request.organization.name,
        "request_title": request.title,
        "people_affected": request.people_affected,
        "distance_km": round(
            distance_km(donation.pickup_latitude, donation.pickup_longitude, request.latitude, request.longitude), 1
        ),
        "why": _why(record),
        "steps": _steps(record, donation.pickup_city),
    }


def donation_journey(db: Session, user: User, donation_id: int) -> dict:
    donation = _load(db, donation_id)
    # Donors only see their own donations; others' are reported as not found (no information leak).
    if donation is None or (user.role == UserRole.DONOR and donation.donor_id != user.id):
        raise NotFoundError("Donation not found.")

    records = [
        record
        for item in donation.items
        for record in item.distributions
        if record.status != DistributionStatus.CANCELLED
    ]
    records.sort(key=lambda r: r.id)

    def moved(status: DistributionStatus) -> int:
        return sum(r.quantity for r in records if r.status == status)

    reached: dict[int, int] = {}  # request id -> people it serves, for requests this donation delivered to
    for record in records:
        request = record.request_item.request
        if record.status == DistributionStatus.DELIVERED and request.people_affected:
            reached[request.id] = request.people_affected
    cities = list(dict.fromkeys(r.request_item.request.city for r in records))

    return {
        "donation_id": donation.id,
        "status": donation.status,
        "pickup_city": donation.pickup_city,
        "pledged_at": donation.created_at,
        "reviewed_at": donation.reviewed_at,
        "totals": {
            "pledged": sum(item.quantity for item in donation.items),
            "in_stock": sum(item.quantity_available for item in donation.items)
            if donation.status in MATCHABLE_DONATION_STATUSES
            else 0,
            "waiting_for_pickup": moved(DistributionStatus.ALLOCATED),
            "on_the_way": moved(DistributionStatus.IN_TRANSIT),
            "delivered": moved(DistributionStatus.DELIVERED),
            "requests_reached": len(reached),
            "people_reached": sum(reached.values()),
            "cities": cities,
        },
        "routes": [_route(record, donation) for record in records],
    }
