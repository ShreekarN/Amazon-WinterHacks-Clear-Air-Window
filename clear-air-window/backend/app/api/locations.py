from fastapi import APIRouter, Query

from app.data_access import load_presets, nearby_payload
from app.errors import AppError

router = APIRouter(prefix="/api/v1")


@router.get("/locations/presets")
def presets() -> dict:
    data = load_presets()
    return data


@router.get("/stations/nearby")
def nearby(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
) -> dict:
    try:
        payload = nearby_payload(latitude, longitude)
    except AppError:
        raise
    return {"latitude": latitude, "longitude": longitude, **payload}
