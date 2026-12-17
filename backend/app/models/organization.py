from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.relief_request import ReliefRequest
    from app.models.user import User


class Organization(TimestampMixin, Base):
    """A relief organization, managed by one ORGANIZATION-role user account."""

    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(150))
    city: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)

    # Admin verification gate: unverified organizations cannot submit requests.
    is_verified: Mapped[bool] = mapped_column(default=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    owner: Mapped["User"] = relationship(back_populates="organization", foreign_keys=[user_id])
    verified_by: Mapped["User | None"] = relationship(foreign_keys=[verified_by_id])
    requests: Mapped[list["ReliefRequest"]] = relationship(back_populates="organization")
