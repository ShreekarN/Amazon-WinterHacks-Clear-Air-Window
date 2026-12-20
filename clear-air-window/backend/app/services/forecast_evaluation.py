from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from app.clock import now_utc, parse_iso, utc_iso

LEAD_BUCKETS = (
    ("1-6h", 1, 6),
    ("6-24h", 6, 24),
    ("24-48h", 24, 48),
    ("48-72h", 48, 72),
)

MIN_UNIQUE_HOURS = 24
MIN_DISTINCT_DATES = 3


def lead_bucket(lead_hours: float) -> str | None:
    if 1 <= lead_hours <= 6:
        return "1-6h"
    if 6 < lead_hours <= 24:
        return "6-24h"
    if 24 < lead_hours <= 48:
        return "24-48h"
    if 48 < lead_hours <= 72:
        return "48-72h"
    return None


def select_one_snapshot(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministic rule: prefer the smallest lead time, then the latest retrieval."""
    return sorted(
        candidates,
        key=lambda row: (float(row.get("lead_hours") or 999), str(row.get("retrieved_at") or "")),
        reverse=False,
    )[0]


def metrics(pairs: list[tuple[float, float]]) -> dict[str, float | int | None]:
    if not pairs:
        return {
            "sample_count": 0,
            "mae": None,
            "rmse": None,
            "mean_bias": None,
            "underestimation_percentage": None,
        }
    errors = [forecast - observed for forecast, observed in pairs]
    abs_errors = [abs(err) for err in errors]
    mae = sum(abs_errors) / len(abs_errors)
    rmse = math.sqrt(sum(err * err for err in errors) / len(errors))
    bias = sum(errors) / len(errors)
    under = 100.0 * sum(1 for forecast, observed in pairs if forecast < observed) / len(pairs)
    return {
        "sample_count": len(pairs),
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "mean_bias": round(bias, 3),
        "underestimation_percentage": round(under, 2),
    }


def _align_hour(value: str) -> str:
    ts = parse_iso(value).replace(minute=0, second=0, microsecond=0)
    return utc_iso(ts)


def unique_hourly_observations(observations: list[dict[str, Any]], pollutant: str) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in observations:
        if row.get("pollutant") not in {None, pollutant}:
            continue
        if row.get("value_ug_m3") is None:
            continue
        grouped[_align_hour(str(row["measurement_timestamp"]))].append(row)
    unique: dict[str, dict[str, Any]] = {}
    for key, rows in grouped.items():
        values = sorted(float(row["value_ug_m3"]) for row in rows)
        mid = (
            values[len(values) // 2]
            if len(values) % 2
            else (values[len(values) // 2 - 1] + values[len(values) // 2]) / 2
        )
        chosen = dict(rows[-1])
        chosen["value_ug_m3"] = mid
        chosen["measurement_timestamp"] = key
        unique[key] = chosen
    return unique


def representative_series(
    matched_pairs: list[dict[str, Any]], lead_time_bucket: str | None = None
) -> list[dict[str, Any]]:
    """One forecast per observation hour so charts stay chronological and single-valued."""
    filtered = matched_pairs
    if lead_time_bucket and lead_time_bucket != "all":
        filtered = [row for row in matched_pairs if row.get("lead_time_bucket") == lead_time_bucket]
    by_hour: dict[str, dict[str, Any]] = {}
    for pair in filtered:
        key = pair["valid_time"]
        current = by_hour.get(key)
        if current is None or float(pair.get("lead_hours") or 999) < float(current.get("lead_hours") or 999):
            by_hour[key] = pair
        elif float(pair.get("lead_hours") or 999) == float(current.get("lead_hours") or 999) and str(
            pair.get("retrieved_at") or ""
        ) > str(current.get("retrieved_at") or ""):
            by_hour[key] = pair
    return [by_hour[key] for key in sorted(by_hour)]


def evaluate(
    *,
    station_id: str,
    pollutant: str,
    snapshots: list[dict[str, Any]],
    observations: list[dict[str, Any]],
    model_domain: str = "cams_global",
) -> dict[str, Any]:
    obs_map = unique_hourly_observations(observations, pollutant)

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for snap in snapshots:
        if snap.get("station_id") not in {None, station_id} and snap.get("location_id") not in {None, station_id}:
            # Keep snapshots archived for this station or its coordinate location.
            pass
        if snap.get("pollutant") not in {None, pollutant}:
            continue
        if snap.get("model_domain") not in {None, model_domain}:
            continue
        retrieved = parse_iso(str(snap["retrieved_at"]))
        valid = parse_iso(str(snap["valid_time"]))
        if retrieved >= valid:
            continue
        if snap.get("value_ug_m3") is None:
            continue
        lead = float(snap.get("lead_hours") or ((valid - retrieved).total_seconds() / 3600))
        bucket = lead_bucket(lead)
        if not bucket:
            continue
        valid_key = _align_hour(str(snap["valid_time"]))
        grouped[(valid_key, bucket)].append({**snap, "lead_hours": lead, "valid_key": valid_key})

    matched_pairs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for (valid_key, bucket), candidates in grouped.items():
        chosen = select_one_snapshot(candidates)
        observation = obs_map.get(valid_key)
        if not observation:
            continue
        matched_pairs[bucket].append(
            {
                "valid_time": valid_key,
                "retrieved_at": chosen["retrieved_at"],
                "forecast": float(chosen["value_ug_m3"]),
                "observation": float(observation["value_ug_m3"]),
                "error": round(float(chosen["value_ug_m3"]) - float(observation["value_ug_m3"]), 3),
                "lead_hours": chosen["lead_hours"],
                "lead_time_bucket": bucket,
                "station_id": station_id,
                "pollutant": pollutant,
                "model_domain": model_domain,
            }
        )

    results = []
    evaluated_at = now_utc()
    all_pairs = [pair for rows in matched_pairs.values() for pair in rows]
    all_pairs.sort(key=lambda row: (row["valid_time"], row["lead_hours"]))
    unique_hours = {pair["valid_time"] for pair in all_pairs}
    dates = {parse_iso(pair["valid_time"]).date() for pair in all_pairs}
    overall_ok = len(unique_hours) >= MIN_UNIQUE_HOURS and len(dates) >= MIN_DISTINCT_DATES

    for bucket, _, _ in [(name, low, high) for name, low, high in LEAD_BUCKETS]:
        pairs = sorted(matched_pairs.get(bucket, []), key=lambda row: row["valid_time"])
        pair_hours = {pair["valid_time"] for pair in pairs}
        pair_dates = {parse_iso(pair["valid_time"]).date() for pair in pairs}
        sufficient = len(pair_hours) >= MIN_UNIQUE_HOURS and len(pair_dates) >= MIN_DISTINCT_DATES
        stats = metrics([(pair["forecast"], pair["observation"]) for pair in pairs])
        period_start = min((parse_iso(pair["valid_time"]) for pair in pairs), default=evaluated_at)
        period_end = max((parse_iso(pair["valid_time"]) for pair in pairs), default=evaluated_at)
        results.append(
            {
                "station_id": station_id,
                "model_domain": model_domain,
                "pollutant": pollutant,
                "evaluation_period_start": utc_iso(period_start),
                "evaluation_period_end": utc_iso(period_end),
                "lead_time_bucket": bucket,
                "sample_count": stats["sample_count"],
                "unique_observation_hours": len(pair_hours),
                "distinct_dates": len(pair_dates),
                "mae": stats["mae"] if sufficient else None,
                "rmse": stats["rmse"] if sufficient else None,
                "mean_bias": stats["mean_bias"] if sufficient else None,
                "underestimation_percentage": stats["underestimation_percentage"] if sufficient else None,
                "status": "sufficient_data" if sufficient else "insufficient_data",
                "evaluated_at": utc_iso(evaluated_at),
                "matched_pairs": pairs,
                "notes": [
                    "These figures describe observed model-versus-station performance, not venue-level forecast accuracy."
                ],
            }
        )

    representative = representative_series(all_pairs)
    overall_stats = metrics([(pair["forecast"], pair["observation"]) for pair in representative])
    status = "sufficient_data" if overall_ok else "insufficient_data"
    period_start = min((parse_iso(pair["valid_time"]) for pair in all_pairs), default=None)
    period_end = max((parse_iso(pair["valid_time"]) for pair in all_pairs), default=None)
    return {
        "station_id": station_id,
        "status": status,
        "sample_count": len(all_pairs),
        "matched_pair_count": len(all_pairs),
        "unique_observation_hours": len(unique_hours),
        "distinct_dates": len(dates),
        "evaluation_period_start": None if not period_start else utc_iso(period_start),
        "evaluation_period_end": None if not period_end else utc_iso(period_end),
        "mae": overall_stats["mae"] if overall_ok else None,
        "rmse": overall_stats["rmse"] if overall_ok else None,
        "mean_bias": overall_stats["mean_bias"] if overall_ok else None,
        "underestimation_percentage": overall_stats["underestimation_percentage"] if overall_ok else None,
        "buckets": results,
        "matched_pairs": all_pairs,
        "chart_series": representative,
        "chart_method": (
            "One representative forecast per observation hour: shortest lead time, then latest retrieval. "
            "The series is sorted by observation time."
        ),
        "message": (
            None
            if overall_ok
            else "Forecast evaluation is collecting data. Insufficient unique matched observation hours are currently available."
        ),
        "limitations": [
            "A regional model forecast and a ground-level station measurement represent different spatial scales.",
            "Do not interpret the error metrics as an exact accuracy percentage.",
            "Overall sufficiency uses unique matched observation hours and distinct dates, not the count of lead-time pairs.",
        ],
    }
