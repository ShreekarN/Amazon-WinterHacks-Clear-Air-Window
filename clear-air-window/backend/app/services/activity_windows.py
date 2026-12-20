from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.clock import hour_floor, parse_iso, utc_iso


def _as_dt(value: datetime | str) -> datetime:
    if isinstance(value, datetime):
        return value
    return parse_iso(value)


def generate_windows(
    *,
    location_id: str,
    forecasts: list[dict[str, Any]],
    duration_hours: int,
    earliest_start: datetime,
    latest_finish: datetime,
    threshold_pm25: float,
) -> list[dict[str, Any]]:
    hourly = []
    for row in forecasts:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        value = row.get("value_ug_m3")
        if value is None:
            continue
        hourly.append(
            {
                "valid_time": _as_dt(row["valid_time"]),
                "value_ug_m3": float(value),
            }
        )
    hourly.sort(key=lambda row: row["valid_time"])
    by_time = {row["valid_time"]: row["value_ug_m3"] for row in hourly}
    start = hour_floor(earliest_start)
    finish_limit = latest_finish
    windows: list[dict[str, Any]] = []
    cursor = start
    while cursor + timedelta(hours=duration_hours) <= finish_limit:
        hours = [cursor + timedelta(hours=i) for i in range(duration_hours)]
        values = [by_time.get(ts) for ts in hours]
        if any(value is None for value in values):
            cursor += timedelta(hours=1)
            continue
        numbers = [float(value) for value in values]  # type: ignore[arg-type]
        average = sum(numbers) / len(numbers)
        maximum = max(numbers)
        exposure = sum(numbers)  # µg·h/m³ at 1-hour resolution
        above = sum(1 for value in numbers if value > threshold_pm25)
        windows.append(
            {
                "location_id": location_id,
                "start": utc_iso(cursor),
                "end": utc_iso(cursor + timedelta(hours=duration_hours)),
                "average_pm25": round(average, 2),
                "maximum_pm25": round(maximum, 2),
                "exposure_proxy": round(exposure, 2),
                "hours_above_threshold": above,
                "hourly_values": [{"valid_time": utc_iso(hours[i]), "pm25": numbers[i]} for i in range(duration_hours)],
                "meets_threshold": maximum <= threshold_pm25,
            }
        )
        cursor += timedelta(hours=1)
    windows.sort(key=lambda row: (row["average_pm25"], row["maximum_pm25"], row["start"]))
    for index, window in enumerate(windows, start=1):
        window["rank"] = index
    return windows


def best_windows(windows: list[dict[str, Any]], limit: int = 4) -> list[dict[str, Any]]:
    if not windows:
        return []
    preferred = [row for row in windows if row["meets_threshold"]]
    source = preferred or windows
    return source[:limit]


def forecasts_effectively_identical(
    series_a: list[dict[str, Any]],
    series_b: list[dict[str, Any]],
    epsilon: float = 0.5,
) -> bool:
    map_a = {
        str(row.get("valid_time")): row.get("value_ug_m3") for row in series_a if row.get("pollutant", "pm25") == "pm25"
    }
    map_b = {
        str(row.get("valid_time")): row.get("value_ug_m3") for row in series_b if row.get("pollutant", "pm25") == "pm25"
    }
    keys = sorted(set(map_a) & set(map_b))
    if len(keys) < 3:
        return False
    diffs = []
    for key in keys:
        if map_a[key] is None or map_b[key] is None:
            continue
        diffs.append(abs(float(map_a[key]) - float(map_b[key])))
    if not diffs:
        return False
    return max(diffs) <= epsilon
