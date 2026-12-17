"""Status lifecycles for donations and relief requests, and a race-safe way to change status."""

from enum import StrEnum

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.enums import DonationStatus as D
from app.models.enums import RequestStatus as R
from app.services.errors import ConflictError

# Every status change the platform allows. Anything not listed here is rejected.
DONATION_TRANSITIONS: dict[D, set[D]] = {
    D.PENDING: {D.APPROVED, D.REJECTED, D.CANCELLED},
    D.APPROVED: {D.ASSIGNED, D.CANCELLED},
    D.ASSIGNED: {D.COLLECTED, D.APPROVED},  # back to APPROVED if its allocations are released
    D.COLLECTED: {D.DELIVERED},
    D.DELIVERED: set(),
    D.REJECTED: set(),
    D.CANCELLED: set(),
}

REQUEST_TRANSITIONS: dict[R, set[R]] = {
    R.SUBMITTED: {R.UNDER_REVIEW, R.REJECTED, R.CANCELLED},
    R.UNDER_REVIEW: {R.APPROVED, R.REJECTED, R.CANCELLED},
    R.APPROVED: {R.PARTIALLY_FULFILLED, R.FULFILLED, R.CANCELLED},
    R.PARTIALLY_FULFILLED: {R.FULFILLED},
    R.FULFILLED: set(),
    R.REJECTED: set(),
    R.CANCELLED: set(),
}


def status_label(status: StrEnum) -> str:
    return status.value.replace("_", " ").lower()


def change_status(
    db: Session, obj, *, to: StrEnum, allowed_from: set[StrEnum], action: str, entity: str | None = None, **values
) -> None:
    """Move `obj` to status `to` if it is currently in `allowed_from`.

    Uses a conditional UPDATE (compare-and-set): if two admins act at the same moment,
    only one update matches the expected current status, so an action can never be
    applied twice. Does not commit - the caller commits together with related changes.
    `entity` names the object in error messages (default: derived from the class name).
    """
    entity = entity or obj.__class__.__name__.replace("Relief", "").lower()
    if obj.status not in allowed_from:
        raise ConflictError(f"This {entity} is {status_label(obj.status)} and cannot be {action}.")

    model = type(obj)
    result = db.execute(
        update(model)
        .where(model.id == obj.id, model.status.in_(allowed_from))
        .values(status=to, **values)
        .execution_options(synchronize_session="fetch")
    )
    if result.rowcount != 1:
        db.rollback()
        raise ConflictError(f"This {entity} was just changed by someone else. Refresh and try again.")
