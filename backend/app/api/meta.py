from fastapi import APIRouter
from pydantic import BaseModel

from app.core.locations import all_cities
from app.models.enums import CATEGORY_LABELS, CONDITION_LABELS, URGENCY_LABELS

router = APIRouter(tags=["meta"])


class Option(BaseModel):
    value: str
    label: str


class CityOption(BaseModel):
    name: str
    state: str


class MetaResponse(BaseModel):
    categories: list[Option]
    conditions: list[Option]
    urgencies: list[Option]
    cities: list[CityOption]


@router.get("/meta", response_model=MetaResponse)
def meta() -> MetaResponse:
    """Option lists for forms, so the frontend never hard-codes backend enums."""
    return MetaResponse(
        categories=[Option(value=k, label=v) for k, v in CATEGORY_LABELS.items()],
        conditions=[Option(value=k, label=v) for k, v in CONDITION_LABELS.items()],
        urgencies=[Option(value=k, label=v) for k, v in URGENCY_LABELS.items()],
        cities=[CityOption(name=c.name, state=c.state) for c in all_cities()],
    )
