from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, enum_column
from app.models.enums import ItemCategory, RequestStatus, Urgency

if TYPE_CHECKING:
    from app.models.matching import DistributionRecord
    from app.models.organization import Organization
    from app.models.user import User


class ReliefRequest(TimestampMixin, Base):
    __tablename__ = "relief_requests"
    __table_args__ = (
        CheckConstraint("people_affected IS NULL OR people_affected > 0", name="people_affected_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    urgency: Mapped[Urgency] = mapped_column(enum_column(Urgency))  # as reported by the organization
    people_affected: Mapped[int | None]
    status: Mapped[RequestStatus] = mapped_column(
        enum_column(RequestStatus), default=RequestStatus.SUBMITTED, index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(300))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # AI priority analysis: score 0-100, level, and the factors behind it.
    ai_priority_score: Mapped[float | None] = mapped_column(Float)
    ai_priority_level: Mapped[str | None] = mapped_column(String(20))
    ai_priority_factors: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    # Latest AI matching analysis per item: recommended, unmet, and stock that was excluded (and why).
    ai_match_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    ai_matched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    organization: Mapped["Organization"] = relationship(back_populates="requests")
    reviewed_by: Mapped["User | None"] = relationship(foreign_keys=[reviewed_by_id])
    items: Mapped[list["RequestItem"]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
        order_by="RequestItem.id",
    )


class RequestItem(Base):
    """One requested category. allocated = reserved by approved matches; fulfilled = delivered."""

    __tablename__ = "request_items"
    __table_args__ = (
        UniqueConstraint("request_id", "category"),
        CheckConstraint("quantity_requested > 0", name="requested_positive"),
        CheckConstraint(
            "quantity_allocated >= 0 AND quantity_allocated <= quantity_requested", name="allocated_within_requested"
        ),
        CheckConstraint(
            "quantity_fulfilled >= 0 AND quantity_fulfilled <= quantity_allocated", name="fulfilled_within_allocated"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("relief_requests.id", ondelete="CASCADE"), index=True)
    category: Mapped[ItemCategory] = mapped_column(enum_column(ItemCategory), index=True)
    quantity_requested: Mapped[int]
    quantity_allocated: Mapped[int] = mapped_column(default=0)
    quantity_fulfilled: Mapped[int] = mapped_column(default=0)

    request: Mapped[ReliefRequest] = relationship(back_populates="items")
    distributions: Mapped[list["DistributionRecord"]] = relationship(viewonly=True, order_by="DistributionRecord.id")

    @property
    def quantity_remaining(self) -> int:
        """Still needs to be matched (not yet reserved by an approved allocation)."""
        return self.quantity_requested - self.quantity_allocated
