from fastapi import APIRouter

from app.models import RecommendationRequest
from app.services.analysis import recommend

router = APIRouter(prefix="/api/v1")


@router.post("/recommendations")
def recommendations(body: RecommendationRequest) -> dict:
    return recommend(body.model_dump())
