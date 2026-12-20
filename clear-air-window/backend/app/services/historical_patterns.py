from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.clock import parse_iso


def percentile_linear(values: list[float], p: float) -> float | None:
    """Linear interpolation between closest ranks (Hyndman-Fan type 7)."""
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * p
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[int(rank)]
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def _stats(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"median": None, "mean": None, "p25": None, "p75": None, "sample_count": 0}
    return {
        "median": round(percentile_linear(values, 0.5) or 0.0, 2),
        "mean": round(sum(values) / len(values), 2),
        "p25": round(percentile_linear(values, 0.25) or 0.0, 2),
        "p75": round(percentile_linear(values, 0.75) or 0.0, 2),
        "sample_count": len(values),
    }


def analyse_history(
    observations: list[dict[str, Any]],
    *,
    timezone_name: str,
    history_days: int,
) -> dict[str, Any]:
    tz = ZoneInfo(timezone_name)
    hour_values: dict[int, list[float]] = defaultdict(list)
    hour_dates: dict[int, set[str]] = defaultdict(set)
    dow_values: dict[int, list[float]] = defaultdict(list)
    heat_values: dict[tuple[int, int], list[float]] = defaultdict(list)
    heat_dates: dict[tuple[int, int], set[str]] = defaultdict(set)
    timestamps: list[datetime] = []

    for row in observations:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        value = row.get("value_ug_m3")
        if value is None:
            continue
        ts = parse_iso(str(row["measurement_timestamp"])).astimezone(tz)
        timestamps.append(ts)
        date_key = ts.date().isoformat()
        hour_values[ts.hour].append(float(value))
        hour_dates[ts.hour].add(date_key)
        dow_values[ts.weekday()].append(float(value))
        heat_values[(ts.weekday(), ts.hour)].append(float(value))
        heat_dates[(ts.weekday(), ts.hour)].add(date_key)

    expected_hours = history_days * 24
    coverage = 0.0 if expected_hours == 0 else min(100.0, 100.0 * len(observations) / expected_hours)
    hourly = []
    for hour in range(24):
        stats = _stats(hour_values[hour])
        distinct_days = len(hour_dates[hour])
        hourly.append(
            {
                "hour_of_day": hour,
                **stats,
                "distinct_days": distinct_days,
                "sufficient": distinct_days >= 7,
            }
        )
    weekly = []
    for dow in range(7):
        weekly.append({"day_of_week": dow, **_stats(dow_values[dow])})
    heatmap = []
    for dow in range(7):
        for hour in range(24):
            stats = _stats(heat_values[(dow, hour)])
            distinct_days = len(heat_dates[(dow, hour)])
            heatmap.append(
                {
                    "day_of_week": dow,
                    "hour_of_day": hour,
                    **stats,
                    "distinct_days": distinct_days,
                    "sufficient": distinct_days >= 3,
                    "median": stats["median"] if distinct_days >= 3 else None,
                    "display_median": stats["median"] if stats["sample_count"] else None,
                    "limited": bool(stats["sample_count"]) and distinct_days < 3,
                }
            )

    sufficient_hours = [row for row in hourly if row["sufficient"] and row["median"] is not None]
    lowest = min(sufficient_hours, key=lambda row: row["median"], default=None)
    highest = max(sufficient_hours, key=lambda row: row["median"], default=None)
    warning = None
    if coverage < 70:
        warning = "Historical coverage is below 70 percent; results are partial."
    if not sufficient_hours:
        warning = (
            warning + " " if warning else ""
        ) + "Hour-of-day samples are insufficient for an unqualified weekly pattern."

    return {
        "history_days": history_days,
        "timezone": timezone_name,
        "coverage_percentage": round(coverage, 1),
        "observation_count": len(observations),
        "hourly": hourly,
        "weekly": weekly,
        "heatmap": heatmap,
        "lowest_typical_hour": lowest,
        "highest_typical_hour": highest,
        "warning": warning,
        "data_type": "historical_summary",
        "percentile_method": "linear interpolation of closest ranks (type 7)",
    }


def anomaly_label(value: float | None, hour_stats: dict[str, Any] | None) -> str:
    if value is None or not hour_stats or not hour_stats.get("sufficient"):
        return "insufficient_history"
    p25 = hour_stats.get("p25")
    p75 = hour_stats.get("p75")
    if p25 is None or p75 is None:
        return "insufficient_history"
    if value < p25:
        return "lower_than_typical"
    if value > p75:
        return "higher_than_typical"
    return "within_typical_range"
