"""Donation use cases: submit, list, review (approve/reject) and cancel."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.locations import get_city
from app.database.base import utcnow
from app.models import DistributionRecord, Donation, DonationItem, ReliefRequest, RequestItem, User
from app.models.enums import DonationStatus, MovementType, UserRole
from app.schemas.donation import DonationCreate
from app.services.ai_analysis import classify
from app.services.errors import ConflictError, NotFoundError
from app.services.inventory import record_movement
from app.services.workflow import change_status


def _query():
    # populate_existing: always return fresh values, even for objects already in the session.
    return (
        select(Donation)
        .options(
            selectinload(Donation.items)
            .selectinload(DonationItem.distributions)
            .joinedload(DistributionRecord.request_item)
            .joinedload(RequestItem.request)
            .joinedload(ReliefRequest.organization),
            joinedload(Donation.donor),
        )
        .execution_options(populate_existing=True)
    )


def create_donation(
    db: Session, donor: User, data: DonationCreate, *, coordinates: tuple[float, float] | None = None
) -> Donation:
    """Submit a donation (status PENDING). `coordinates` lets seed data set a precise pickup point;
    otherwise the city centre is used."""
    city = get_city(data.pickup_city)
    latitude, longitude = coordinates or (city.latitude, city.longitude)
    donation = Donation(
        donor_id=donor.id,
        description=data.description,
        pickup_city=city.name,
        pickup_latitude=latitude,
        pickup_longitude=longitude,
        items=[DonationItem(category=i.category, condition=i.condition, quantity=i.quantity) for i in data.items],
    )
    classify(donation)  # AI check of the description against the item lines, shown to the reviewer
    db.add(donation)
    db.commit()
    return get_donation(db, donor, donation.id)


def list_donations(db: Session, user: User, status: DonationStatus | None = None) -> list[Donation]:
    stmt = _query().order_by(Donation.created_at.desc(), Donation.id.desc())
    if user.role == UserRole.DONOR:
        stmt = stmt.where(Donation.donor_id == user.id)
    if status is not None:
        stmt = stmt.where(Donation.status == status)
    return list(db.scalars(stmt).unique())


def get_donation(db: Session, user: User, donation_id: int) -> Donation:
    donation = db.scalars(_query().where(Donation.id == donation_id)).unique().one_or_none()
    # Donors only see their own donations; others' are reported as not found (no information leak).
    if donation is None or (user.role == UserRole.DONOR and donation.donor_id != user.id):
        raise NotFoundError("Donation not found.")
    return donation


def approve_donation(db: Session, admin: User, donation_id: int) -> Donation:
    donation = get_donation(db, admin, donation_id)
    change_status(
        db,
        donation,
        to=DonationStatus.APPROVED,
        allowed_from={DonationStatus.PENDING},
        action="approved",
        reviewed_by_id=admin.id,
        reviewed_at=utcnow(),
        rejection_reason=None,
    )
    for item in donation.items:
        record_movement(db, item, MovementType.RECEIVED, item.quantity, actor=admin, note=f"Donation #{donation.id} approved")
    db.commit()
    return get_donation(db, admin, donation_id)


def reject_donation(db: Session, admin: User, donation_id: int, reason: str) -> Donation:
    donation = get_donation(db, admin, donation_id)
    change_status(
        db,
        donation,
        to=DonationStatus.REJECTED,
        allowed_from={DonationStatus.PENDING},
        action="rejected",
        reviewed_by_id=admin.id,
        reviewed_at=utcnow(),
        rejection_reason=reason,
    )
    db.commit()
    return get_donation(db, admin, donation_id)


def cancel_donation(db: Session, donor: User, donation_id: int) -> Donation:
    """A donor may withdraw a donation until any of it has been allocated to a request."""
    donation = get_donation(db, donor, donation_id)
    if any(item.quantity_allocated > 0 for item in donation.items):
        raise ConflictError("Part of this donation is already allocated to a relief request, so it cannot be cancelled.")

    was_approved = donation.status == DonationStatus.APPROVED
    change_status(
        db,
        donation,
        to=DonationStatus.CANCELLED,
        allowed_from={DonationStatus.PENDING, DonationStatus.APPROVED},
        action="cancelled",
    )
    if was_approved:  # stock leaves the inventory
        for item in donation.items:
            record_movement(
                db, item, MovementType.WITHDRAWN, item.quantity, actor=donor, note=f"Donation #{donation.id} cancelled"
            )
    db.commit()
    return get_donation(db, donor, donation_id)
