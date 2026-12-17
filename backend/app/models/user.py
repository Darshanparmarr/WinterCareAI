from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, enum_column
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.organization import Organization


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[UserRole] = mapped_column(enum_column(UserRole), index=True)
    is_active: Mapped[bool] = mapped_column(default=True)

    # Set only for users with the ORGANIZATION role (one organization per account).
    organization: Mapped["Organization | None"] = relationship(
        back_populates="owner",
        foreign_keys="Organization.user_id",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} ({self.role})>"
