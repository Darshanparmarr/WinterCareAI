from fastapi import APIRouter

from app.api.deps import AdminUser, DonorOrAdmin
from app.schemas.matching import ClassificationOut, ClassifyRequest, EngineStatusOut
from app.services import ai_engine

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/classify", response_model=ClassificationOut)
def classify(body: ClassifyRequest, _user: DonorOrAdmin):
    """Structure a free-text donation description into items, quantities and conditions.

    Used by the donation form to fill in item lines from what the donor wrote. Rule-based
    and deterministic; nothing is stored. Runs on the AWS Lambda when AI_ENGINE=lambda.
    """
    result, run = ai_engine.classify_description(body.description)
    return {**result, "engine_run": run.as_dict()}


@router.get("/engine", response_model=EngineStatusOut)
def engine_status(_admin: AdminUser):
    """Where the AI engine runs, and in Lambda mode whether the Lambda answers right now."""
    return ai_engine.status()
