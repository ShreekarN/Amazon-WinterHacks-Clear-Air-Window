from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.clock import hour_floor, now_utc, parse_iso, utc_iso


def _hour(value: datetime) -> datetime:
    return value.replace(minute=0, second=0, microsecond=0)


def recovery_comparison_threshold(
    forecasts: list[dict[str, Any]],
    selected_threshold: float | None,
) -> float | None:
    """Return the analytical recovery target.

    A selected comparison target is used as-is. Automatic comparison uses the
    lowest available forecast hour plus 5 µg/m³. It never falls back to a hidden
    60 µg/m³ cutoff.
    """
    if selected_threshold is not None:
        return float(selected_threshold)
    values = [float(row["value_ug_m3"]) for row in forecasts if row.get("value_ug_m3") is not None]
    if not values:
        return None
    return round(min(values) + 5.0, 2)


def detect_recovery(
    forecasts: list[dict[str, Any]],
    *,
    threshold_pm25: float,
    minimum_recovery_hours: int,
    now: datetime | None = None,
    activity_start: datetime | None = None,
    activity_end: datetime | None = None,
    comparison_mode: str | None = None,
) -> dict[str, Any]:
    now = now or now_utc()
    current_hour = hour_floor(now)
    raw: list[dict[str, Any]] = []
    for row in forecasts:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        valid = _hour(parse_iso(str(row["valid_time"])))
        value = None if row.get("value_ug_m3") is None else float(row["value_ug_m3"])
        raw.append({"valid_time": valid, "value": value})
    raw.sort(key=lambda row: row["valid_time"])

    # Keep upcoming and current hours. Expired hours are not upcoming recovery.
    series = [row for row in raw if row["valid_time"] + timedelta(hours=1) > now]
    if not series:
        return {
            "current_pm25": None,
            "currently_above_threshold": None,
            "temporary_windows": [],
            "sustained_windows": [],
            "upcoming_spikes": [],
            "unknown_periods": [],
            "first_sustained": None,
            "horizon_end": None,
            "limitations": ["No upcoming hourly forecast values were available for recovery analysis."],
            "hourly": [],
        }

    current_row = next((row for row in series if row["valid_time"] == current_hour), series[0])
    current = current_row["value"]
    currently_above = None if current is None else current > threshold_pm25

    periods: list[dict[str, Any]] = []
    spikes: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    index = 0
    while index < len(series):
        row = series[index]
        if row["value"] is None:
            start_idx = index
            while index < len(series) and series[index]["value"] is None:
                index += 1
            chunk = series[start_idx:index]
            unknown.append(
                {
                    "start": utc_iso(chunk[0]["valid_time"]),
                    "end": utc_iso(chunk[-1]["valid_time"] + timedelta(hours=1)),
                    "duration_hours": len(chunk),
                    "kind": "unknown",
                    "end_unknown": index >= len(series),
                }
            )
            continue

        below = row["value"] <= threshold_pm25
        start_idx = index
        index += 1
        while index < len(series):
            nxt = series[index]
            prev = series[index - 1]
            consecutive = nxt["valid_time"] == prev["valid_time"] + timedelta(hours=1)
            if not consecutive or nxt["value"] is None or (nxt["value"] <= threshold_pm25) != below:
                break
            index += 1
        chunk = series[start_idx:index]
        values = [float(item["value"]) for item in chunk]
        next_row = series[index] if index < len(series) else None
        consecutive_next = bool(
            next_row
            and next_row["valid_time"] == chunk[-1]["valid_time"] + timedelta(hours=1)
            and next_row["value"] is not None
        )
        end_unknown = next_row is None or not consecutive_next
        item = {
            "start": utc_iso(chunk[0]["valid_time"]),
            "end": None if next_row is None else utc_iso(chunk[-1]["valid_time"] + timedelta(hours=1)),
            "duration_hours": len(chunk),
            "average_pm25": round(sum(values) / len(values), 2),
            "maximum_pm25": round(max(values), 2),
            "end_unknown": end_unknown,
        }
        if below:
            kind = "sustained_improvement" if len(chunk) >= minimum_recovery_hours else "temporary_improvement"
            item["kind"] = kind
            item["followed_by_spike"] = bool(consecutive_next and next_row and next_row["value"] > threshold_pm25)
            periods.append(item)
        else:
            item["kind"] = "elevated"
            spikes.append(item)

    temporary = [row for row in periods if row["kind"] == "temporary_improvement"]
    sustained = [row for row in periods if row["kind"] == "sustained_improvement"]
    relevant = []
    if activity_start and activity_end:
        for item in periods + spikes:
            start = parse_iso(item["start"])
            end = parse_iso(item["end"]) if item.get("end") else start + timedelta(hours=item["duration_hours"])
            if start < activity_end and end > activity_start:
                relevant.append(item)

    limitations = [
        "Forecast values are regional model estimates, not station observations.",
        "A forecast improvement does not prove that a pollution episode has ended.",
        "Missing forecast hours break a recovery period. Missing data is not treated as improvement.",
    ]
    comparison_label = (
        "automatic comparison level" if (comparison_mode or "").lower() == "automatic" else "selected comparison target"
    )
    if current is None:
        summary = "The current modelled PM2.5 hour is missing, so recovery status is unknown."
    elif currently_above:
        summary = f"Current modelled PM2.5 is above the {comparison_label}."
    else:
        summary = (
            f"Current modelled PM2.5 is already at or below the {comparison_label}. "
            "Upcoming lower-pollution periods are shown without claiming recovery from an existing episode."
        )
    return {
        "current_pm25": current,
        "currently_above_threshold": currently_above,
        "temporary_windows": temporary,
        "sustained_windows": sustained,
        "upcoming_spikes": spikes,
        "unknown_periods": unknown,
        "first_sustained": sustained[0] if sustained else None,
        "horizon_end": utc_iso(series[-1]["valid_time"] + timedelta(hours=1)),
        "threshold_pm25": threshold_pm25,
        "minimum_recovery_hours": minimum_recovery_hours,
        "summary": summary,
        "limitations": limitations,
        "activity_window_periods": relevant,
        "hourly": [{"valid_time": utc_iso(row["valid_time"]), "pm25": row["value"]} for row in series],
    }
