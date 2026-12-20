from __future__ import annotations

import time
from typing import Any

from app.errors import AppError
from app.http_client import request_json

_LAST_CALL = 0.0
OSRM_FOOT_URL = "https://routing.openstreetmap.de/routed-foot/route/v1/foot"
USER_AGENT = "ClearAirWindow/1.0 (hackathon planner; https://github.com/ShreekarN/Amazon-WinterHacks-Clear-Air-Window)"


def pedestrian_route(
    origin: dict[str, Any],
    destination: dict[str, Any],
) -> dict[str, Any]:
    """Return a real pedestrian route from the public OSRM foot service.

    Distance and duration come from the routing engine. The route is not a
    street-level pollution measurement.
    """
    global _LAST_CALL
    elapsed = time.time() - _LAST_CALL
    if elapsed < 1.0:
        time.sleep(1.0 - elapsed)
    coords = (
        f"{float(origin['longitude'])},{float(origin['latitude'])};"
        f"{float(destination['longitude'])},{float(destination['latitude'])}"
    )
    payload = request_json(
        "GET",
        f"{OSRM_FOOT_URL}/{coords}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        params={"overview": "full", "geometries": "geojson", "steps": "false"},
    )
    _LAST_CALL = time.time()
    routes = payload.get("routes") if isinstance(payload, dict) else None
    if not routes:
        raise AppError("ROUTE_UNAVAILABLE", "A pedestrian route could not be calculated for these places.", 502)
    route = routes[0]
    geometry = ((route.get("geometry") or {}).get("coordinates")) or []
    return {
        "origin_id": origin.get("id"),
        "origin_name": origin.get("name"),
        "destination_id": destination.get("id"),
        "destination_name": destination.get("name"),
        "distance_m": round(float(route.get("distance") or 0), 1),
        "duration_s": round(float(route.get("duration") or 0), 1),
        "coordinates": [[float(lat), float(lon)] for lon, lat in geometry],
        "profile": "foot",
        "source": "osrm-foot",
        "attribution": "Route geometry © OpenStreetMap contributors, via OSRM foot routing.",
        "pollution_note": (
            "This is a geographical walking or running route. Regional CAMS forecasts do not provide "
            "street-level pollution along the path."
        ),
    }
