from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.clock import parse_iso, utc_iso
from app.services.activity_windows import best_windows, generate_windows

# A consecutive hourly rise of this size is treated as a forecast increase.
FORECAST_INCREASE_UG_M3 = 15.0

ACTIVITY_RULES = {
    "running": {
        "preferred_duration_hours": 1,
        "venue_kinds": ["park", "landmark"],
        "notes": [
            "Running compares continuous forecast hours, venue peaks and real pedestrian route distance.",
            "The plan highlights the forecast peak during the run and can offer a shorter one-hour alternative.",
            "Route distance is geographical. Regional forecasts are not street-level pollution.",
        ],
    },
    "walking": {
        "preferred_duration_hours": 1,
        "venue_kinds": ["park", "landmark"],
        "notes": [
            "Walking keeps flexible start times, nearby park alternatives and real pedestrian routes.",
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

    session_peaks = []
    uninterrupted = []
    event_spikes = []
    for row in location_results:
        window = row.get("best_window") or {}
        hourly = window.get("hourly_values") or []
        if hourly:
            peak = max(hourly, key=lambda item: item.get("pm25") or 0)
            session_peaks.append(
                {
                    "location_id": row["location"]["id"],
                    "location_name": row["location"]["name"],
                    "peak_pm25": peak.get("pm25"),
                    "peak_time": peak.get("valid_time"),
                    "window_start": window.get("start"),
                    "window_end": window.get("end"),
                }
            )
        best = row.get("best_window") or {}
        if best:
            values = [item.get("pm25") for item in (best.get("hourly_values") or []) if item.get("pm25") is not None]
            rise = None if len(values) < 2 else round(max(values) - min(values), 2)
            uninterrupted.append(
                {
                    "location_id": row["location"]["id"],
                    "location_name": row["location"]["name"],
                    "start": best.get("start"),
                    "end": best.get("end"),
                    "average_pm25": best.get("average_pm25"),
                    "maximum_pm25": best.get("maximum_pm25"),
                    "forecast_rise_ug_m3": rise,
                    "uninterrupted": True,
                    "rise_during_session": bool(rise is not None and rise >= FORECAST_INCREASE_UG_M3),
                }
            )
        event_spikes.extend(
            forecast_increases(
                location_id=row["location"]["id"],
                location_name=row["location"]["name"],
                forecasts=(row.get("forecast") or {}).get("hourly") or [],
                earliest_start=earliest_start,
                latest_finish=latest_finish,
            )
        )

    workflow = {
        "running": "distance_route_and_venue_comparison",
        "walking": "flexible_pedestrian_comparison",
        "cricket": "uninterrupted_sports_ground_session",
        "event": "event_duration_spike_and_postponement",
        "other": "flexible_duration_and_location",
    }.get(activity_type, "flexible_duration_and_location")

    return {
        "activity_type": activity_type,
        "duration_hours": duration_hours,
        "workflow": workflow,
        "notes": rules["notes"],
        "suggested_venues": venue_suggestions(presets or [], activity_type),
        "shorter_duration_alternative": shorter,
        "alternative_start_times": start_alternatives[:6],
        "session_peaks": session_peaks,
        "uninterrupted_sessions": uninterrupted[:6],
        "event_spikes": event_spikes[:6],
        "venue_routes": [],
        "exposure_proxy_note": (
            "Exposure proxy is forecast concentration multiplied by hours. "
            "It is a comparison metric, not a person's inhaled dose, and it does not use activity intensity multipliers."
        ),
        "forecast_resolution_hours": 1,
        "routes": [],
        "spike_rule_ug_m3": FORECAST_INCREASE_UG_M3,
    }


def forecast_increases(
    *,
    location_id: str,
    location_name: str,
    forecasts: list[dict[str, Any]],
    earliest_start,
    latest_finish,
) -> list[dict[str, Any]]:
    """Flag consecutive hourly forecast increases inside the selected range.

    Recovery 'elevated' periods can last many hours above a comparison level.
    Those long stretches are not treated as outdoor-event pollution spikes.
    """
    start = earliest_start if isinstance(earliest_start, datetime) else parse_iso(str(earliest_start))
    finish = latest_finish if isinstance(latest_finish, datetime) else parse_iso(str(latest_finish))
    series = []
    for row in forecasts:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        if row.get("value_ug_m3") is None or not row.get("valid_time"):
            continue
        valid = parse_iso(str(row["valid_time"]))
        if valid < start or valid >= finish:
            continue
        series.append({"valid_time": valid, "pm25": float(row["value_ug_m3"])})
    series.sort(key=lambda item: item["valid_time"])
    spikes = []
    for index in range(1, len(series)):
        previous = series[index - 1]
        current = series[index]
        if current["valid_time"] != previous["valid_time"] + timedelta(hours=1):
            continue
        increase = current["pm25"] - previous["pm25"]
        if increase < FORECAST_INCREASE_UG_M3:
            continue
        spikes.append(
            {
                "location_id": location_id,
                "location_name": location_name,
                "start": utc_iso(current["valid_time"]),
                "previous_time": utc_iso(previous["valid_time"]),
                "from_pm25": round(previous["pm25"], 2),
                "to_pm25": round(current["pm25"], 2),
                "increase_ug_m3": round(increase, 2),
                "maximum_pm25": round(current["pm25"], 2),
                "kind": "forecast_increase",
            }
        )
    return spikes


def later_window_postponement(
    *,
    location_results: list[dict[str, Any]],
    recommended_window: dict[str, Any] | None,
    duration_hours: int,
    threshold_pm25: float | None,
    latest_finish,
    comparison_mode: str = "automatic",
) -> dict[str, Any] | None:
    if not recommended_window:
        return None
    recommended_end = parse_iso(str(recommended_window["end"]))
    finish_limit = latest_finish if isinstance(latest_finish, datetime) else parse_iso(str(latest_finish))
    threshold_applied = comparison_mode != "automatic" and threshold_pm25 is not None
    candidates: list[dict[str, Any]] = []
    for row in location_results:
        forecasts = (row.get("forecast") or {}).get("hourly") or []
        if not forecasts:
            continue
        horizon_end = max(
            parse_iso(str(item["valid_time"])) for item in forecasts if item.get("valid_time")
        ) + timedelta(hours=1)
        windows = generate_windows(
            location_id=row["location"]["id"],
            forecasts=forecasts,
            duration_hours=duration_hours,
            earliest_start=recommended_end,
            latest_finish=horizon_end,
            threshold_pm25=threshold_pm25 if threshold_applied else None,
        )
        for window in windows:
            if parse_iso(str(window["start"])) < recommended_end:
                continue
            candidates.append({**window, "location": row["location"]})
    if not candidates:
        return None
    if threshold_applied:
        compliant = [row for row in candidates if row.get("meets_threshold")]
        pool = compliant or candidates
    else:
        pool = candidates
    pool.sort(key=lambda item: (item["average_pm25"], item["maximum_pm25"], item["start"]))
    later = pool[0]
    current_meets = bool(recommended_window.get("meets_threshold")) if threshold_applied else True
    later_meets = bool(later.get("meets_threshold")) if threshold_applied else True
    substantially_lower = later["average_pm25"] + 5 < recommended_window["average_pm25"]
    target_later_met = threshold_applied and later_meets and not current_meets
    if not substantially_lower and not target_later_met:
        return None
    outside = parse_iso(str(later["start"])) >= finish_limit or parse_iso(str(later["end"])) > finish_limit
    reason = (
        "A later window meets the selected comparison target."
        if target_later_met and not substantially_lower
        else "A substantially lower forecast window of the same duration exists later."
    )
    return {
        "suggested": True,
        "reason": reason,
        "outside_selected_range": outside,
        "period": {
            "location_id": later["location"]["id"],
            "location_name": later["location"]["name"],
            "start": later["start"],
            "end": later["end"],
            "average_pm25": later["average_pm25"],
            "maximum_pm25": later["maximum_pm25"],
            "meets_threshold": later.get("meets_threshold") if threshold_applied else None,
        },
    }
