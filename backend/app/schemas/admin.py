from pydantic import BaseModel

from app.models.enums import ItemCategory, MovementType
from app.schemas.common import ORMModel, UtcDatetime
from app.schemas.user import UserBrief


class OrganizationOut(ORMModel):
    id: int
    name: str
    city: str
    is_verified: bool
    verified_at: UtcDatetime | None
    created_at: UtcDatetime
    owner: UserBrief


class CategoryStock(BaseModel):
    category: ItemCategory
    label: str
    pending_review: int
    received: int
    allocated: int
    delivered: int
    available: int
    open_demand: int
    shortfall: int


class MovementOut(BaseModel):
    id: int
    movement_type: MovementType
    category: ItemCategory
    quantity: int
    donation_id: int
    actor_name: str | None
    note: str | None
    created_at: UtcDatetime


class InventoryOut(BaseModel):
    categories: list[CategoryStock]
    totals: dict[str, int]
    recent_movements: list[MovementOut]
