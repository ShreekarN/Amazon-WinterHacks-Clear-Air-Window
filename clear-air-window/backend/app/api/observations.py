from fastapi import APIRouter, Query

from app.services.analysis import current_observations

router = APIRouter(prefix="/api/v1")


@router.get("/observations/current")
def current(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
) -> dict:
    return current_observations(latitude, longitude)
