from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.clock import now_utc, parse_iso, utc_iso
from app.services.pollution_standards import cpcb_pm25_category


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


def hourly_pm25_series(
    observations: list[dict[str, Any]],
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[dict[str, Any]]:
    """Collapse valid PM2.5 records to one value per UTC hour.

    Multiple sensors in the same hour are combined with the median so coverage
    is counted by unique observation intervals, not raw record count.
    """
    grouped: dict[str, list[float]] = defaultdict(list)
    meta: dict[str, dict[str, Any]] = {}
    for row in observations:
        if row.get("pollutant") not in {None, "pm25"}:
            continue
        value = row.get("value_ug_m3")
        if value is None:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(number) or number < 0:
            continue
        ts = parse_iso(str(row["measurement_timestamp"])).replace(minute=0, second=0, microsecond=0)
        if start and ts < start:
            continue
        if end and ts > end:
            continue
        key = utc_iso(ts)
        grouped[key].append(number)
        meta[key] = row
    series = []
    for key in sorted(grouped):
        values = grouped[key]
        series.append(
            {
                **meta[key],
                "pollutant": "pm25",
                "measurement_timestamp": key,
                "value_ug_m3": round(percentile_linear(values, 0.5) or values[0], 3),
                "sensor_count": len(values),
                "aggregation": "median_of_valid_pm25_sensors",
            }
        )
    return series


def analyse_history(
    observations: list[dict[str, Any]],
    *,
    timezone_name: str,
    history_days: int,
    period_start: datetime | None = None,
    period_end: datetime | None = None,
) -> dict[str, Any]:
    tz = ZoneInfo(timezone_name)
    end = period_end or now_utc()
    start = period_start or (end - timedelta(days=history_days))
    series = hourly_pm25_series(observations, start=start, end=end)

    hour_values: dict[int, list[float]] = defaultdict(list)
    hour_dates: dict[int, set[str]] = defaultdict(set)
    dow_values: dict[int, list[float]] = defaultdict(list)
    heat_values: dict[tuple[int, int], list[float]] = defaultdict(list)
    heat_dates: dict[tuple[int, int], set[str]] = defaultdict(set)
    timestamps: list[datetime] = []

    for row in series:
        ts = parse_iso(str(row["measurement_timestamp"])).astimezone(tz)
        timestamps.append(ts)
        date_key = ts.date().isoformat()
        value = float(row["value_ug_m3"])
        hour_values[ts.hour].append(value)
        hour_dates[ts.hour].add(date_key)
        dow_values[ts.weekday()].append(value)
        heat_values[(ts.weekday(), ts.hour)].append(value)
        heat_dates[(ts.weekday(), ts.hour)].add(date_key)

    expected_hours = history_days * 24
    unique_hours = len(series)
    coverage = 0.0 if expected_hours == 0 else min(100.0, 100.0 * unique_hours / expected_hours)
    hourly = []
    for hour in range(24):
        stats = _stats(hour_values[hour])
        distinct_days = len(hour_dates[hour])
        hourly.append(
            {
                "hour_of_day": hour,
                **stats,
                "distinct_days": distinct_days,
                "sufficient": distinct_days >= min(7, history_days),
            }
        )
    weekly = []
    for dow in range(7):
        weekly.append({"day_of_week": dow, **_stats(dow_values[dow])})

    # A 7-day request can contain each weekday only once, so one Monday is not
    # treated as a reliable recurring Monday pattern.
    heatmap_min_days = 3 if history_days >= 30 else 2
    heatmap = []
    displayed_values: list[float] = []
    for dow in range(7):
        for hour in range(24):
            stats = _stats(heat_values[(dow, hour)])
            distinct_days = len(heat_dates[(dow, hour)])
            display = stats["median"] if stats["sample_count"] else None
            if display is not None:
                displayed_values.append(float(display))
            heatmap.append(
                {
                    "day_of_week": dow,
                    "hour_of_day": hour,
                    **stats,
                    "distinct_days": distinct_days,
                    "sufficient": distinct_days >= heatmap_min_days,
                    "median": stats["median"] if distinct_days >= heatmap_min_days else None,
                    "display_median": display,
                    "limited": bool(stats["sample_count"]) and distinct_days < heatmap_min_days,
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

    last_24 = [row for row in series if parse_iso(row["measurement_timestamp"]) >= end - timedelta(hours=24)]
    avg_24 = None
    if len(last_24) >= 18:
        avg_24 = sum(float(row["value_ug_m3"]) for row in last_24) / len(last_24)

    scale_max = max(displayed_values) if displayed_values else 160
    scale_min = min(displayed_values) if displayed_values else 0

    return {
        "history_days": history_days,
        "timezone": timezone_name,
        "period_start": utc_iso(start),
        "period_end": utc_iso(end),
        "coverage_percentage": round(coverage, 1),
        "coverage_status": "sufficient" if coverage >= 70 else "partial",
        "observation_count": unique_hours,
        "raw_record_count": len(observations),
        "hourly": hourly,
        "weekly": weekly,
        "heatmap": heatmap,
        "heatmap_scale": {
            "min": round(scale_min, 1),
            "max": round(max(scale_max, scale_min + 1), 1),
            "units": "µg/m³",
            "note": "Colour intensity follows the displayed concentration range. Lower relative values are not labelled safe.",
        },
        "heatmap_min_distinct_days": heatmap_min_days,
        "lowest_typical_hour": lowest,
        "highest_typical_hour": highest,
        "warning": warning,
        "pm25_24h_average": None if avg_24 is None else round(avg_24, 2),
        "pm25_24h_category": cpcb_pm25_category(avg_24),
        "data_type": "historical_summary",
        "percentile_method": "linear interpolation of closest ranks (type 7)",
        "sensor_aggregation": "median of valid PM2.5 sensors in the same hour",
        "first_observation": utc_iso(min(timestamps)) if timestamps else None,
        "last_observation": utc_iso(max(timestamps)) if timestamps else None,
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


def window_historical_context(
    hourly_values: list[dict[str, Any]],
    hourly_stats: list[dict[str, Any]],
    timezone_name: str,
) -> str:
    """Compare each activity hour with the historical pattern for that local hour."""
    if not hourly_values or not hourly_stats:
        return "insufficient_history"
    tz = ZoneInfo(timezone_name)
    labels = []
    by_hour = {int(row["hour_of_day"]): row for row in hourly_stats}
    for item in hourly_values:
        local = parse_iso(str(item["valid_time"])).astimezone(tz)
        labels.append(anomaly_label(item.get("pm25"), by_hour.get(local.hour)))
    if not labels or all(label == "insufficient_history" for label in labels):
        return "insufficient_history"
    if any(label == "higher_than_typical" for label in labels):
        return "higher_than_typical"
    if all(label == "lower_than_typical" for label in labels):
        return "lower_than_typical"
    if any(label == "insufficient_history" for label in labels):
        return "insufficient_history"
    return "within_typical_range"
