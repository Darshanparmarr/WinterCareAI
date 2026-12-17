"""Runs of the cold-wave watch: the early warning and the appeals it raised."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import WatchTrigger
from app.database.base import Base, enum_column, utcnow
from app.models.user import User


class ColdWaveWatch(Base):
    """One run of the watch. The newest run is the one shown to donors and admins."""

    __tablename__ = "cold_wave_watches"

    id: Mapped[int] = mapped_column(primary_key=True)
    trigger: Mapped[WatchTrigger] = mapped_column(enum_column(WatchTrigger))
    runtime: Mapped[str] = mapped_column(String(32), doc="local | aws-lambda")
    note: Mapped[str | None] = mapped_column(Text, doc="Why the Lambda was not used, if it was not.")
    engine: Mapped[str] = mapped_column(String(32))
    for_date: Mapped[date] = mapped_column(Date)
    report: Mapped[dict[str, Any]] = mapped_column(JSON, doc="The engine's report (app/ai/appeals.py).")
    run_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    run_by: Mapped[User | None] = relationship()
