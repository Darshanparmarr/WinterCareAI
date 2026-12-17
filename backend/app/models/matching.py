"""AI recommendations, approved allocations (distribution records), volunteer
assignments and the inventory movement ledger."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, enum_column, utcnow
from app.models.donation import DonationItem
from app.models.enums import (
    ACTIVE_ASSIGNMENT_STATUSES,
    AssignmentStatus,
    DistributionStatus,
    MovementType,
    RecommendationStatus,
)
from app.models.relief_request import RequestItem
from app.models.user import User


class AIRecommendation(Base):
    """A ranked suggestion: give `recommended_quantity` of a donation item to a request item."""

    __tablename__ = "ai_recommendations"
    __table_args__ = (
        CheckConstraint("recommended_quantity > 0", name="recommended_positive"),
        CheckConstraint("score >= 0 AND score <= 100", name="score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    request_item_id: Mapped[int] = mapped_column(ForeignKey("request_items.id"), index=True)
    donation_item_id: Mapped[int] = mapped_column(ForeignKey("donation_items.id"), index=True)
    rank: Mapped[int]
    recommended_quantity: Mapped[int]
    score: Mapped[float] = mapped_column(Float)
    factors: Mapped[dict[str, Any]] = mapped_column(JSON)
    explanation: Mapped[str] = mapped_column(Text)
    status: Mapped[RecommendationStatus] = mapped_column(
        enum_column(RecommendationStatus), default=RecommendationStatus.PENDING, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    request_item: Mapped[RequestItem] = relationship()
    donation_item: Mapped[DonationItem] = relationship()
    reviewed_by: Mapped[User | None] = relationship()


class DistributionRecord(TimestampMixin, Base):
    """An approved allocation of stock from a donation item to a request item."""

    __tablename__ = "distribution_records"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    recommendation_id: Mapped[int | None] = mapped_column(ForeignKey("ai_recommendations.id"), unique=True)
    donation_item_id: Mapped[int] = mapped_column(ForeignKey("donation_items.id"), index=True)
    request_item_id: Mapped[int] = mapped_column(ForeignKey("request_items.id"), index=True)
    quantity: Mapped[int]
    status: Mapped[DistributionStatus] = mapped_column(
        enum_column(DistributionStatus), default=DistributionStatus.ALLOCATED, index=True
    )
    approved_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    recommendation: Mapped[AIRecommendation | None] = relationship()
    donation_item: Mapped[DonationItem] = relationship()
    request_item: Mapped[RequestItem] = relationship()
    approved_by: Mapped[User] = relationship()
    assignments: Mapped[list["VolunteerAssignment"]] = relationship(
        back_populates="distribution", order_by="VolunteerAssignment.id"
    )


_ACTIVE = ", ".join(f"'{s.value}'" for s in ACTIVE_ASSIGNMENT_STATUSES)


class VolunteerAssignment(TimestampMixin, Base):
    """A volunteer's pickup-and-delivery task for one distribution record."""

    __tablename__ = "volunteer_assignments"
    __table_args__ = (
        # At most one active (assigned / accepted / picked up) task per distribution,
        # enforced by the database even if two admins assign at the same moment.
        Index(
            "uq_volunteer_assignments_one_active",
            "distribution_id",
            unique=True,
            sqlite_where=text(f"status IN ({_ACTIVE})"),
            postgresql_where=text(f"status IN ({_ACTIVE})"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    distribution_id: Mapped[int] = mapped_column(ForeignKey("distribution_records.id"), index=True)
    volunteer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[AssignmentStatus] = mapped_column(
        enum_column(AssignmentStatus), default=AssignmentStatus.ASSIGNED, index=True
    )
    notes: Mapped[str | None] = mapped_column(String(300))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    distribution: Mapped[DistributionRecord] = relationship(back_populates="assignments")
    volunteer: Mapped[User] = relationship(foreign_keys=[volunteer_id])
    assigned_by: Mapped[User] = relationship(foreign_keys=[assigned_by_id])


class InventoryMovement(Base):
    """Append-only ledger of every stock change - the inventory audit trail."""

    __tablename__ = "inventory_movements"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    donation_item_id: Mapped[int] = mapped_column(ForeignKey("donation_items.id"), index=True)
    distribution_id: Mapped[int | None] = mapped_column(ForeignKey("distribution_records.id"))
    movement_type: Mapped[MovementType] = mapped_column(enum_column(MovementType), index=True)
    quantity: Mapped[int]
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    donation_item: Mapped[DonationItem] = relationship()
    actor: Mapped[User | None] = relationship()
