from __future__ import annotations

from typing import Any

from app.errors import AppError
from app.providers.routing import pedestrian_route


def plan_activity_routes(
    *,
    activity_type: str,
    locations: list[dict[str, Any]],
    suggested_venues: list[dict[str, Any]],
    preferred_route_km: float | None = None,
    origin: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    if activity_type not in {"running", "walking"}:
        return []
    if not locations and not origin:
        return []
    start = origin or locations[0]
    destinations: list[dict[str, Any]] = []
    for row in locations:
        if row.get("id") == start.get("id"):
            continue
        destinations.append(row)
    if len(destinations) < 2:
        for venue in suggested_venues:
            if venue.get("id") == start.get("id"):
                continue
            if any(item.get("id") == venue.get("id") for item in destinations):
                continue
            destinations.append(venue)
            if len(destinations) >= 2:
                break
    routes: list[dict[str, Any]] = []
    for destination in destinations[:2]:
        try:
            route = pedestrian_route(start, destination)
        except AppError as exc:
            routes.append(
                {
                    "origin_id": start.get("id"),
                    "origin_name": start.get("name"),
                    "destination_id": destination.get("id"),
                    "destination_name": destination.get("name"),
                    "status": "unavailable",
                    "message": exc.message,
                    "profile": "foot",
                }
            )
            continue
        route["status"] = "ok"
        route["activity_type"] = activity_type
        distance_km = (route.get("distance_m") or 0) / 1000
        if activity_type == "running":
            route["label"] = (
                "Running uses the pedestrian network for distance and duration. "
                "It is not a separate street-level pollution route."
            )
            if preferred_route_km is not None:
                route["preferred_route_km"] = preferred_route_km
                route["distance_gap_km"] = round(abs(distance_km - preferred_route_km), 2)
        else:
            route["label"] = "Walking route distance and duration come from pedestrian routing."
        routes.append(route)
    if activity_type == "running" and preferred_route_km is not None:
        routes.sort(key=lambda row: row.get("distance_gap_km") if row.get("status") == "ok" else 10**9)
    elif activity_type == "walking":
        routes.sort(key=lambda row: row.get("duration_s") if row.get("status") == "ok" else 10**9)
    return routes
