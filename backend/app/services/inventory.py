"""Inventory = a live view computed from donation items + an append-only movement ledger.
Nothing stores running totals, so the numbers cannot drift from the real items."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Donation, DonationItem, InventoryMovement, ReliefRequest, RequestItem, User
from app.models.enums import CATEGORY_LABELS, DonationStatus, MovementType, RequestStatus

# Donations whose items count as received stock (approved and beyond).
IN_STOCK_STATUSES = (DonationStatus.APPROVED, DonationStatus.ASSIGNED, DonationStatus.COLLECTED, DonationStatus.DELIVERED)
# Requests whose unmatched quantities count as open demand.
OPEN_REQUEST_STATUSES = (RequestStatus.APPROVED, RequestStatus.PARTIALLY_FULFILLED)


def record_movement(
    db: Session,
    item: DonationItem,
    movement_type: MovementType,
    quantity: int,
    *,
    actor: User | None,
    note: str | None = None,
    distribution_id: int | None = None,
) -> None:
    if quantity > 0:
        db.add(
            InventoryMovement(
                donation_item_id=item.id,
                movement_type=movement_type,
                quantity=quantity,
                actor_id=actor.id if actor else None,
                note=note,
                distribution_id=distribution_id,
            )
        )


def inventory_summary(db: Session, recent_limit: int = 20) -> dict:
    stock = {
        row.category: row
        for row in db.execute(
            select(
                DonationItem.category,
                func.sum(DonationItem.quantity).label("received"),
                func.sum(DonationItem.quantity_allocated).label("allocated"),
                func.sum(DonationItem.quantity_delivered).label("delivered"),
            )
            .join(Donation)
            .where(Donation.status.in_(IN_STOCK_STATUSES))
            .group_by(DonationItem.category)
        )
    }
    pending = dict(
        db.execute(
            select(DonationItem.category, func.sum(DonationItem.quantity))
            .join(Donation)
            .where(Donation.status == DonationStatus.PENDING)
            .group_by(DonationItem.category)
        ).all()
    )
    demand = dict(
        db.execute(
            select(RequestItem.category, func.sum(RequestItem.quantity_requested - RequestItem.quantity_allocated))
            .join(ReliefRequest)
            .where(ReliefRequest.status.in_(OPEN_REQUEST_STATUSES))
            .group_by(RequestItem.category)
        ).all()
    )

    categories = []
    for category, label in CATEGORY_LABELS.items():
        row = stock.get(category)
        received = int(row.received) if row else 0
        allocated = int(row.allocated) if row else 0
        delivered = int(row.delivered) if row else 0
        available = received - allocated
        open_demand = int(demand.get(category) or 0)
        categories.append(
            {
                "category": category,
                "label": label,
                "pending_review": int(pending.get(category) or 0),
                "received": received,
                "allocated": allocated,
                "delivered": delivered,
                "available": available,
                "open_demand": open_demand,
                "shortfall": max(open_demand - available, 0),
            }
        )

    totals = {
        key: sum(c[key] for c in categories)
        for key in ("pending_review", "received", "allocated", "delivered", "available", "open_demand", "shortfall")
    }

    movements = db.scalars(
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.donation_item), joinedload(InventoryMovement.actor))
        .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc())
        .limit(recent_limit)
    ).all()
    recent = [
        {
            "id": m.id,
            "movement_type": m.movement_type,
            "category": m.donation_item.category,
            "quantity": m.quantity,
            "donation_id": m.donation_item.donation_id,
            "actor_name": m.actor.full_name if m.actor else None,
            "note": m.note,
            "created_at": m.created_at,
        }
        for m in movements
    ]
    return {"categories": categories, "totals": totals, "recent_movements": recent}
