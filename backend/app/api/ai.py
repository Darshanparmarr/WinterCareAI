from fastapi import APIRouter

from app.ai.classifier import classify_donation
from app.api.deps import DonorOrAdmin
from app.schemas.matching import ClassificationOut, ClassifyRequest

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/classify", response_model=ClassificationOut)
def classify(body: ClassifyRequest, _user: DonorOrAdmin):
    """Structure a free-text donation description into items, quantities and conditions.

    Used by the donation form to fill in item lines from what the donor wrote. Rule-based
    and deterministic; nothing is stored.
    """
    return classify_donation(body.description)
