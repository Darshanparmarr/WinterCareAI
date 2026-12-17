from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, enum_column
from app.models.enums import DonationStatus, ItemCategory, ItemCondition

if TYPE_CHECKING:
    from app.models.matching import DistributionRecord
    from app.models.user import User


class Donation(TimestampMixin, Base):
    __tablename__ = "donations"

    id: Mapped[int] = mapped_column(primary_key=True)
    donor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    description: Mapped[str] = mapped_column(Text)
    pickup_city: Mapped[str] = mapped_column(String(80))
    pickup_latitude: Mapped[float] = mapped_column(Float)
    pickup_longitude: Mapped[float] = mapped_column(Float)
    status: Mapped[DonationStatus] = mapped_column(
        enum_column(DonationStatus), default=DonationStatus.PENDING, index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(300))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Output of the AI classifier at submission time, kept for audit.
    ai_classification: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    donor: Mapped["User"] = relationship(foreign_keys=[donor_id])
    reviewed_by: Mapped["User | None"] = relationship(foreign_keys=[reviewed_by_id])
    items: Mapped[list["DonationItem"]] = relationship(
        back_populates="donation",
        cascade="all, delete-orphan",
        order_by="DonationItem.id",
    )

    @property
    def allocations(self) -> list[dict[str, Any]]:
        """Where this donation's items are going: approved allocations that were not cancelled."""
        return [
            {
                "id": record.id,
                "category": item.category,
                "quantity": record.quantity,
                "status": record.status,
                "organization_name": record.request_item.request.organization.name,
                "city": record.request_item.request.city,
                "delivered_at": record.delivered_at,
            }
            for item in self.items
            for record in item.distributions
            if record.status != "CANCELLED"
        ]


class DonationItem(Base):
    """One line of a donation (category + condition). This row is the unit of inventory:
    available stock = quantity - quantity_allocated."""

    __tablename__ = "donation_items"
    __table_args__ = (
        UniqueConstraint("donation_id", "category", "condition"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("quantity_allocated >= 0 AND quantity_allocated <= quantity", name="allocated_within_quantity"),
        CheckConstraint(
            "quantity_delivered >= 0 AND quantity_delivered <= quantity_allocated", name="delivered_within_allocated"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    donation_id: Mapped[int] = mapped_column(ForeignKey("donations.id", ondelete="CASCADE"), index=True)
    category: Mapped[ItemCategory] = mapped_column(enum_column(ItemCategory), index=True)
    condition: Mapped[ItemCondition] = mapped_column(enum_column(ItemCondition))
    quantity: Mapped[int]
    quantity_allocated: Mapped[int] = mapped_column(default=0)
    quantity_delivered: Mapped[int] = mapped_column(default=0)

    donation: Mapped[Donation] = relationship(back_populates="items")
    distributions: Mapped[list["DistributionRecord"]] = relationship(viewonly=True, order_by="DistributionRecord.id")

    @property
    def quantity_available(self) -> int:
        return self.quantity - self.quantity_allocated
