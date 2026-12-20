from fastapi import APIRouter, Query

from app.config import get_settings
from app.errors import AppError
from app.services.analysis import history_payload

router = APIRouter(prefix="/api/v1")


@router.get("/history/patterns")
def patterns(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    days: int = Query(30),
    timezone: str | None = None,
) -> dict:
    if days not in {7, 30, 90}:
        raise AppError("INVALID_HISTORY_RANGE", "History period must be 7, 30 or 90 days.", 422)
    return history_payload(latitude, longitude, days, timezone or get_settings().default_timezone)
