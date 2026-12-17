from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints


def _as_utc(value: datetime) -> datetime:
    # SQLite returns naive datetimes; they are stored in UTC, so label them as such
    # (serialises with "Z", so browsers convert to local time correctly).
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]

# Trimmed, non-empty text of bounded length.
def Text(min_length: int, max_length: int):  # noqa: N802 - reads like a type
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ReasonBody(BaseModel):
    reason: Text(3, 300) = Field(description="Shown to the submitter.")


class Message(BaseModel):
    detail: str
