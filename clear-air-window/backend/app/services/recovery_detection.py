from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.clock import parse_iso, utc_iso


def detect_recovery(
    forecasts: list[dict[str, Any]],
    *,
    threshold_pm25: float,
    minimum_recovery_hours: int,
) -> dict[str, Any]:
    series = []
    for row in forecasts:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        if row.get("value_ug_m3") is None:
            continue
        series.append(
            {
                "valid_time": parse_iso(str(row["valid_time"])),
                "value": float(row["value_ug_m3"]),
            }
        )
    series.sort(key=lambda row: row["valid_time"])
    if not series:
        return {
            "current_pm25": None,
            "currently_above_threshold": None,
            "temporary_windows": [],
            "sustained_windows": [],
            "upcoming_spikes": [],
            "first_sustained": None,
            "horizon_end": None,
            "limitations": ["No hourly forecast values were available for recovery analysis."],
        }

    current = series[0]["value"]
    currently_above = current > threshold_pm25
    periods: list[dict[str, Any]] = []
    spikes: list[dict[str, Any]] = []
    index = 0
    while index < len(series):
        below = series[index]["value"] <= threshold_pm25
        start_idx = index
        while index < len(series) and (series[index]["value"] <= threshold_pm25) == below:
            index += 1
        chunk = series[start_idx:index]
        values = [row["value"] for row in chunk]
        end_unknown = index >= len(series)
        end_time = chunk[-1]["valid_time"] + timedelta(hours=1)
        item = {
            "start": utc_iso(chunk[0]["valid_time"]),
            "end": None if end_unknown else utc_iso(end_time),
            "duration_hours": len(chunk),
            "average_pm25": round(sum(values) / len(values), 2),
            "maximum_pm25": round(max(values), 2),
            "end_unknown": end_unknown,
        }
        if below:
            kind = "sustained_improvement" if len(chunk) >= minimum_recovery_hours else "temporary_improvement"
            item["kind"] = kind
            item["followed_by_spike"] = (not end_unknown) and series[index]["value"] > threshold_pm25
            periods.append(item)
        else:
            item["kind"] = "elevated"
            spikes.append(item)

    temporary = [row for row in periods if row["kind"] == "temporary_improvement"]
    sustained = [row for row in periods if row["kind"] == "sustained_improvement"]
    limitations = [
        "Forecast values are regional model estimates, not station observations.",
        "A forecast improvement does not prove that a pollution episode has ended.",
    ]
    if currently_above:
        summary = "Current modelled PM2.5 is above the selected analytical threshold."
    else:
        summary = (
            "Current modelled PM2.5 is already at or below the selected analytical threshold. "
            "Upcoming lower-pollution periods are shown without claiming recovery from an existing episode."
        )
    return {
        "current_pm25": current,
        "currently_above_threshold": currently_above,
        "temporary_windows": temporary,
        "sustained_windows": sustained,
        "upcoming_spikes": spikes,
        "first_sustained": sustained[0] if sustained else None,
        "horizon_end": utc_iso(series[-1]["valid_time"] + timedelta(hours=1)),
        "threshold_pm25": threshold_pm25,
        "minimum_recovery_hours": minimum_recovery_hours,
        "summary": summary,
        "limitations": limitations,
        "hourly": [{"valid_time": utc_iso(row["valid_time"]), "pm25": row["value"]} for row in series],
    }
