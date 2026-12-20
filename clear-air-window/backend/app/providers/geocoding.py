from __future__ import annotations

import time
from typing import Any

from app.errors import AppError
from app.http_client import request_json

_LAST_CALL = 0.0
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "ClearAirWindow/1.0 (hackathon planner; https://github.com/ShreekarN/Amazon-WinterHacks-Clear-Air-Window)"


def search_places(query: str, limit: int = 5) -> list[dict[str, Any]]:
    global _LAST_CALL
    text = (query or "").strip()
    if len(text) < 2:
        raise AppError("INVALID_PLACE_QUERY", "Type at least two characters to search for a place.", 422)
    elapsed = time.time() - _LAST_CALL
    if elapsed < 1.0:
        time.sleep(1.0 - elapsed)
    payload = request_json(
        "GET",
        NOMINATIM_URL,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        params={
            "q": text,
            "format": "json",
            "limit": max(1, min(limit, 5)),
            "addressdetails": 0,
            "countrycodes": "in",
        },
    )
    _LAST_CALL = time.time()
    if not isinstance(payload, list):
        raise AppError("INVALID_GEOCODE_PAYLOAD", "The place search service returned an unexpected response.", 502)
    results = []
    for item in payload:
        try:
            lat = float(item["lat"])
            lon = float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        results.append(
            {
                "id": f"search-{item.get('osm_type', 'place')}-{item.get('osm_id', lat)}",
                "name": item.get("display_name") or text,
                "latitude": lat,
                "longitude": lon,
                "source": "nominatim",
                "attribution": "Place search © OpenStreetMap contributors, via Nominatim.",
            }
        )
    return results
