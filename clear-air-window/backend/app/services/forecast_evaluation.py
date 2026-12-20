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


def evaluate(
    *,
    station_id: str,
    pollutant: str,
    snapshots: list[dict[str, Any]],
    observations: list[dict[str, Any]],
    model_domain: str = "cams_global",
) -> dict[str, Any]:
    obs_map: dict[str, dict[str, Any]] = {}
    for row in observations:
        if row.get("pollutant") not in {None, pollutant}:
            continue
        if row.get("value_ug_m3") is None:
            continue
        key = str(row["measurement_timestamp"])
        # Align to hour.
        ts = parse_iso(key).replace(minute=0, second=0, microsecond=0)
        obs_map[utc_iso(ts)] = row

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for snap in snapshots:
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
        valid_key = utc_iso(valid.replace(minute=0, second=0, microsecond=0))
        grouped[(valid_key, bucket)].append({**snap, "lead_hours": lead, "valid_key": valid_key})

    selected: dict[str, list[dict[str, Any]]] = defaultdict(list)
    matched_pairs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for (valid_key, bucket), candidates in grouped.items():
        chosen = select_one_snapshot(candidates)
        observation = obs_map.get(valid_key)
        if not observation:
            continue
        selected[bucket].append(chosen)
        matched_pairs[bucket].append(
            {
                "valid_time": valid_key,
                "retrieved_at": chosen["retrieved_at"],
                "forecast": float(chosen["value_ug_m3"]),
                "observation": float(observation["value_ug_m3"]),
                "error": round(float(chosen["value_ug_m3"]) - float(observation["value_ug_m3"]), 3),
                "lead_hours": chosen["lead_hours"],
                "lead_time_bucket": bucket,
            }
        )

    results = []
    evaluated_at = now_utc()
    all_pairs = [pair for rows in matched_pairs.values() for pair in rows]
    dates = {parse_iso(pair["valid_time"]).date() for pair in all_pairs}
    overall_ok = len(all_pairs) >= 24 and len(dates) >= 3

    for bucket, _, _ in [(name, low, high) for name, low, high in LEAD_BUCKETS]:
        pairs = matched_pairs.get(bucket, [])
        pair_dates = {parse_iso(pair["valid_time"]).date() for pair in pairs}
        sufficient = len(pairs) >= 24 and len(pair_dates) >= 3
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

    overall_stats = metrics([(pair["forecast"], pair["observation"]) for pair in all_pairs])
    status = "sufficient_data" if overall_ok else "insufficient_data"
    return {
        "station_id": station_id,
        "status": status,
        "sample_count": overall_stats["sample_count"],
        "distinct_dates": len(dates),
        "mae": overall_stats["mae"] if overall_ok else None,
        "rmse": overall_stats["rmse"] if overall_ok else None,
        "mean_bias": overall_stats["mean_bias"] if overall_ok else None,
        "underestimation_percentage": overall_stats["underestimation_percentage"] if overall_ok else None,
        "buckets": results,
        "matched_pairs": all_pairs,
        "message": (
            None
            if overall_ok
            else "Forecast evaluation is collecting data. Insufficient matched historical forecasts are currently available."
        ),
        "limitations": [
            "A regional model forecast and a ground-level station measurement represent different spatial scales.",
            "Do not interpret the error metrics as an exact accuracy percentage.",
        ],
    }
