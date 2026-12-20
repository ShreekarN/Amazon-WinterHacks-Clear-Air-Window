from fastapi import APIRouter, Query

from app.services.analysis import reliability_payload

router = APIRouter(prefix="/api/v1")


@router.get("/reliability")
def reliability(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
) -> dict:
    return reliability_payload(latitude, longitude)


@router.get("/forecast-evaluation")
def forecast_evaluation(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
) -> dict:
    payload = reliability_payload(latitude, longitude)
    return {
        "evaluation": payload["evaluation"],
        "assessment": payload["assessment"],
        "data_mode": payload["data_mode"],
    }
