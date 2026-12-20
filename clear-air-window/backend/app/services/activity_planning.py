from __future__ import annotations

from typing import Any

from app.services.activity_windows import best_windows, generate_windows

ACTIVITY_RULES = {
    "running": {
        "preferred_duration_hours": 1,
        "venue_kinds": ["park", "landmark"],
        "notes": [
            "Running compares continuous forecast hours at parks and outdoor venues.",
            "The plan highlights the forecast peak during the run and can offer a shorter one-hour alternative.",
            "This is not a street-level pollution route.",
        ],
    },
    "walking": {
        "preferred_duration_hours": 1,
        "venue_kinds": ["park", "landmark"],
        "notes": [
            "Walking keeps flexible start times and nearby park or public-place alternatives.",
            "A shorter duration is offered when a complete hourly forecast window exists.",
        ],
    },
    "cricket": {
        "preferred_duration_hours": 2,
        "venue_kinds": ["stadium", "ground"],
        "notes": [
            "Cricket practice prefers stadiums and sports grounds and needs an uninterrupted session.",
            "A forecast rise during the session is flagged, and other continuous practice periods are listed.",
        ],
    },
    "event": {
        "preferred_duration_hours": 3,
        "venue_kinds": ["stadium", "landmark", "ground"],
        "notes": [
            "Outdoor events look for a longer uninterrupted period.",
            "A later postponement is shown separately if it falls outside the originally selected time range.",
        ],
    },
    "other": {
        "preferred_duration_hours": 2,
        "venue_kinds": ["park", "stadium", "landmark", "ground"],
        "notes": ["Other activities keep the chosen duration and locations."],
    },
}


def venue_suggestions(presets: list[dict[str, Any]], activity_type: str) -> list[dict[str, Any]]:
    kinds = set(ACTIVITY_RULES.get(activity_type, ACTIVITY_RULES["other"])["venue_kinds"])
    rows = []
    for item in presets:
        item_kinds = set(item.get("venue_kinds") or [])
        if item_kinds & kinds or not item_kinds:
            rows.append(
                {
                    "id": item["id"],
                    "name": item["name"],
                    "latitude": item["latitude"],
                    "longitude": item["longitude"],
                    "venue_kinds": item.get("venue_kinds") or [],
                    "note": item.get("note"),
                }
            )
    return rows


def activity_plan(
    *,
    activity_type: str,
    duration_hours: int,
    location_results: list[dict[str, Any]],
    earliest_start,
    latest_finish,
    threshold_pm25: float | None,
    presets: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    rules = ACTIVITY_RULES.get(activity_type, ACTIVITY_RULES["other"])
    shorter = None
    if duration_hours > 1 and activity_type in {"running", "walking", "cricket", "other"}:
        shorter_hours = 1 if activity_type in {"running", "walking"} else duration_hours - 1
        shorter_candidates = []
        for row in location_results:
            windows = generate_windows(
                location_id=row["location"]["id"],
                forecasts=row.get("forecast", {}).get("hourly") or [],
                duration_hours=shorter_hours,
                earliest_start=earliest_start,
                latest_finish=latest_finish,
                threshold_pm25=threshold_pm25,
            )
            selected = best_windows(windows, 1, threshold_applied=threshold_pm25 is not None)
            if selected:
                shorter_candidates.append(
                    {
                        "location_id": row["location"]["id"],
                        "location_name": row["location"]["name"],
                        "duration_hours": shorter_hours,
                        **selected[0],
                    }
                )
        shorter_candidates.sort(key=lambda item: (item["average_pm25"], item["maximum_pm25"], item["start"]))
        shorter = shorter_candidates[0] if shorter_candidates else None

    start_alternatives = []
    for row in location_results:
        for window in (row.get("windows") or [])[:3]:
            start_alternatives.append(
                {
                    "location_id": row["location"]["id"],
                    "location_name": row["location"]["name"],
                    "start": window["start"],
                    "end": window["end"],
                    "average_pm25": window["average_pm25"],
                    "maximum_pm25": window["maximum_pm25"],
                    "meets_threshold": window.get("meets_threshold"),
                }
            )
    start_alternatives.sort(key=lambda item: (item["average_pm25"], item["start"]))

    return {
        "activity_type": activity_type,
        "duration_hours": duration_hours,
        "notes": rules["notes"],
        "suggested_venues": venue_suggestions(presets or [], activity_type),
        "shorter_duration_alternative": shorter,
        "alternative_start_times": start_alternatives[:6],
        "exposure_proxy_note": (
            "Exposure proxy is forecast concentration multiplied by hours. "
            "It is a comparison metric, not a person's inhaled dose, and it does not use activity intensity multipliers."
        ),
        "forecast_resolution_hours": 1,
    }
