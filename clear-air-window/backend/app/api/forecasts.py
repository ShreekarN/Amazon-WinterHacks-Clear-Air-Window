from fastapi import APIRouter, Query

from app.services.analysis import forecasts_payload

router = APIRouter(prefix="/api/v1")


@router.get("/forecasts")
def forecasts(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    location_id: str | None = None,
) -> dict:
    return forecasts_payload(latitude, longitude, location_id)
