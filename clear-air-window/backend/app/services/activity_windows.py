from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.clock import hour_ceil, now_utc, parse_iso, to_utc, utc_iso


def _as_dt(value: datetime | str) -> datetime:
    if isinstance(value, datetime):
        return to_utc(value)
    return parse_iso(value)


def generate_windows(
    *,
    location_id: str,
    forecasts: list[dict[str, Any]],
    duration_hours: int,
    earliest_start: datetime,
    latest_finish: datetime,
    threshold_pm25: float | None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Build complete activity windows on actual forecast hours.

    The first eligible start is the earliest forecast hour that is not before
    the user's earliest start and not in an expired period. Windows with any
    missing interval are rejected. A window never starts before the request.
    """
    now = to_utc(now or now_utc())
    earliest = to_utc(earliest_start)
    finish_limit = to_utc(latest_finish)
    effective_earliest = max(earliest, now)
    aligned_start = hour_ceil(effective_earliest)

    hourly: list[dict[str, Any]] = []
    for row in forecasts:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        hourly.append(
            {
                "valid_time": _as_dt(row["valid_time"]),
                "value_ug_m3": None if row.get("value_ug_m3") is None else float(row["value_ug_m3"]),
            }
        )
    hourly.sort(key=lambda row: row["valid_time"])
    by_time = {row["valid_time"]: row["value_ug_m3"] for row in hourly}
    candidate_starts = sorted({row["valid_time"] for row in hourly})

    windows: list[dict[str, Any]] = []
    for cursor in candidate_starts:
        if cursor < aligned_start or cursor < earliest:
            continue
        window_end = cursor + timedelta(hours=duration_hours)
        if window_end > finish_limit:
            continue
        hours = [cursor + timedelta(hours=i) for i in range(duration_hours)]
        values = [by_time.get(ts) for ts in hours]
        if any(value is None for value in values):
            continue
        # Require consecutive forecast intervals with no gaps in the series keys.
        if any(ts not in by_time for ts in hours):
            continue
        numbers = [float(value) for value in values]  # type: ignore[arg-type]
        average = sum(numbers) / len(numbers)
        maximum = max(numbers)
        exposure = sum(numbers)
        if threshold_pm25 is None:
            above = 0
            meets = True
        else:
            above = sum(1 for value in numbers if value > threshold_pm25)
            meets = maximum <= threshold_pm25
        windows.append(
            {
                "location_id": location_id,
                "start": utc_iso(cursor),
                "end": utc_iso(window_end),
                "average_pm25": round(average, 2),
                "maximum_pm25": round(maximum, 2),
                "exposure_proxy": round(exposure, 2),
                "hours_above_threshold": above,
                "hourly_values": [{"valid_time": utc_iso(hours[i]), "pm25": numbers[i]} for i in range(duration_hours)],
                "meets_threshold": meets,
                "threshold_applied": threshold_pm25 is not None,
            }
        )
    windows.sort(key=lambda row: (row["average_pm25"], row["maximum_pm25"], row["exposure_proxy"], row["start"]))
    for index, window in enumerate(windows, start=1):
        window["rank"] = index
    return windows


def best_windows(windows: list[dict[str, Any]], limit: int = 4, threshold_applied: bool = True) -> list[dict[str, Any]]:
    if not windows:
        return []
    if threshold_applied:
        preferred = [row for row in windows if row.get("meets_threshold")]
        source = preferred or windows
    else:
        source = windows
    return source[:limit]


def overlapping_forecast_diff(
    series_a: list[dict[str, Any]],
    series_b: list[dict[str, Any]],
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict[str, Any]:
    map_a = {
        _as_dt(row["valid_time"]): row.get("value_ug_m3") for row in series_a if row.get("pollutant", "pm25") == "pm25"
    }
    map_b = {
        _as_dt(row["valid_time"]): row.get("value_ug_m3") for row in series_b if row.get("pollutant", "pm25") == "pm25"
    }
    keys = sorted(set(map_a) & set(map_b))
    if start is not None:
        start = to_utc(start)
        keys = [key for key in keys if key >= hour_ceil(start) or key >= start]
    if end is not None:
        end = to_utc(end)
        keys = [key for key in keys if key < end]
    usable = []
    missing = 0
    for key in keys:
        if map_a[key] is None or map_b[key] is None:
            missing += 1
            continue
        usable.append(abs(float(map_a[key]) - float(map_b[key])))
    return {
        "overlap_hours": len(usable),
        "missing_hours": missing,
        "max_diff": None if not usable else max(usable),
        "mean_diff": None if not usable else sum(usable) / len(usable),
    }


def forecasts_effectively_identical(
    series_a: list[dict[str, Any]],
    series_b: list[dict[str, Any]],
    epsilon: float = 0.5,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    min_overlap_hours: int = 3,
) -> bool:
    diff = overlapping_forecast_diff(series_a, series_b, start=start, end=end)
    if diff["overlap_hours"] < min_overlap_hours or diff["max_diff"] is None:
        return False
    if diff["missing_hours"]:
        return False
    return float(diff["max_diff"]) <= epsilon


def forecasts_meaningfully_different(
    series_a: list[dict[str, Any]],
    series_b: list[dict[str, Any]],
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    meaningful_diff: float = 5.0,
) -> bool:
    diff = overlapping_forecast_diff(series_a, series_b, start=start, end=end)
    if diff["overlap_hours"] < 3 or diff["max_diff"] is None:
        return False
    return float(diff["max_diff"]) > meaningful_diff
