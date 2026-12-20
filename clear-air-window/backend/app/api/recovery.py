from fastapi import APIRouter, Query

from app.config import get_settings
from app.errors import AppError
from app.services.analysis import recovery_payload

router = APIRouter(prefix="/api/v1")


@router.get("/recovery")
def recovery(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    threshold_pm25: float = Query(60, gt=0, le=1000),
    minimum_recovery_hours: int = Query(12),
    location_id: str | None = None,
) -> dict:
    if minimum_recovery_hours not in {6, 12, 24}:
        raise AppError(
            "INVALID_RECOVERY_HOURS", "Minimum sustained improvement duration must be 6, 12 or 24 hours.", 422
        )
    settings = get_settings()
    return recovery_payload(
        latitude,
        longitude,
        threshold_pm25 if threshold_pm25 else settings.default_threshold_pm25,
        minimum_recovery_hours,
        location_id,
    )
