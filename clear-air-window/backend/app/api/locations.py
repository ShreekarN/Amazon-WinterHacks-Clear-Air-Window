from fastapi import APIRouter, Query

from app.data_access import load_presets, nearby_payload
from app.errors import AppError
from app.providers.geocoding import search_places
from app.services.activity_planning import venue_suggestions
from app.services.pollution_standards import standards_payload

router = APIRouter(prefix="/api/v1")


@router.get("/locations/presets")
def presets() -> dict:
    data = load_presets()
    return data


@router.get("/locations/search")
def search(q: str = Query(..., min_length=2, max_length=120)) -> dict:
    return {
        "query": q,
        "results": search_places(q),
        "attribution": "Place search © OpenStreetMap contributors, via Nominatim.",
    }


@router.get("/locations/venues")
def venues(activity_type: str = Query("other")) -> dict:
    data = load_presets()
    return {"activity_type": activity_type, "venues": venue_suggestions(list(data.get("presets") or []), activity_type)}


@router.get("/standards")
def standards(
    latitude: float | None = Query(None, ge=-90, le=90),
    longitude: float | None = Query(None, ge=-180, le=180),
) -> dict:
    return standards_payload(latitude, longitude)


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
