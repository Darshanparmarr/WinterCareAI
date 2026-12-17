from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, DbSession
from app.schemas.warmth_map import WarmthMapOut
from app.services import warmth_map as service

router = APIRouter(tags=["warmth map"])


@router.get("/public/warmth-map", response_model=WarmthMapOut)
def public_warmth_map(db: DbSession):
    """City totals of need, stock and deliveries, and city-to-city flows of approved
    allocations, with each city's cold-wave level. Public: no names or contact details."""
    return service.warmth_map(db)


@router.get("/warmth-map", response_model=WarmthMapOut)
def warmth_map(
    db: DbSession,
    _admin: AdminUser,
    colder_by: Annotated[float, Query(ge=0, le=service.MAX_COLDER_BY, description="What-if: degrees colder (°C).")] = 0,
):
    """The public map plus the flows AI matching proposes, and with `colder_by` a what-if cold
    snap: cold-wave levels and every open request's AI priority re-computed. Nothing is saved."""
    return service.warmth_map(db, admin=True, colder_by=colder_by)
