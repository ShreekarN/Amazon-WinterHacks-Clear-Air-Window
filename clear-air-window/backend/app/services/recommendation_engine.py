from __future__ import annotations

from typing import Any

# Documented heuristics, not calibrated probabilities.
MEANINGFUL_FORECAST_DIFF = 5.0
IDENTICAL_EPSILON = 0.5


def _evidence_rank(row: dict[str, Any]) -> int:
    reliability = (row.get("reliability") or {}).get("observation_reliability")
    evaluation = row.get("evaluation") or {}
    status = row.get("forecast_evaluation_status") or evaluation.get("status")
    bias = evaluation.get("mean_bias")
    under = evaluation.get("underestimation_percentage")
    disagreement = (row.get("reliability") or {}).get("disagreement_warning")
    score = 0
    if reliability == "high":
        score += 2
    elif reliability == "medium":
        score += 1
    if status == "sufficient_data" and bias is not None and bias >= -20 and (under is None or under < 70):
        score += 1
    if disagreement:
        score -= 1
    if status == "sufficient_data" and bias is not None and bias < -20:
        score -= 1
    return score


def _window_pool(location_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pool = []
    for row in location_results:
        windows = row.get("windows") or ([row["best_window"]] if row.get("best_window") else [])
        for window in windows:
            if not window:
                continue
            pool.append({**window, "location": row["location"], "location_result": row})
    return pool


def _sort_windows(windows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        windows,
        key=lambda row: (
            row["average_pm25"],
            row["maximum_pm25"],
            row.get("exposure_proxy") or 0,
            row["start"],
        ),
    )


def combine_recommendation(
    *,
    location_results: list[dict[str, Any]],
    threshold_pm25: float | None,
    allow_postponement: bool,
    data_mode: str,
    activity_type: str = "other",
    duration_hours: int = 2,
    comparison_mode: str = "custom",
    earliest_start=None,
    latest_finish=None,
) -> dict[str, Any]:
    threshold_applied = comparison_mode != "automatic" and threshold_pm25 is not None
    limitations: list[str] = [
        "Relatively lower forecast pollution is not a guarantee of safe outdoor conditions.",
        "Observations, historical patterns and forecasts are different evidence types and are reported separately.",
        "A nearby current station reading does not prove a forecast several hours or days ahead.",
    ]
    pool = _window_pool(location_results)
    if not pool:
        return {
            "recommended_location_id": None,
            "recommended_window": None,
            "observation_reliability": "unavailable",
            "forecast_evaluation_status": "insufficient_data",
            "historical_context": "insufficient_history",
            "recovery_context": "unknown",
            "reasons": ["No complete forecast activity window could be calculated."],
            "limitations": limitations,
            "ties": [],
            "tied_locations": [],
            "recommendation_status": "unavailable",
            "data_mode": data_mode,
            "threshold_notice": None,
            "postponement": None,
            "comparison_mode": comparison_mode,
        }

    compliant = [row for row in pool if row.get("meets_threshold")] if threshold_applied else pool
    any_compliant = bool(compliant) if threshold_applied else True
    ranked_pool = _sort_windows(compliant if threshold_applied and compliant else pool)
    winner_window = ranked_pool[0]
    winner = winner_window["location_result"]

    # Reliability-aware adjustment: a slightly lower forecast is not definitive
    # when another candidate has stronger evidence and a similar forecast.
    stronger = None
    for candidate in ranked_pool[1:]:
        same_location = candidate["location"]["id"] == winner_window["location"]["id"]
        if same_location:
            continue
        close = abs(candidate["average_pm25"] - winner_window["average_pm25"]) <= MEANINGFUL_FORECAST_DIFF
        if close and _evidence_rank(candidate["location_result"]) > _evidence_rank(winner):
            stronger = candidate
            break
    recommendation_status = "forecast_comparison"
    if stronger:
        winner_window = stronger
        winner = stronger["location_result"]
        recommendation_status = "stronger_supported_alternative"
    elif _evidence_rank(winner) <= 0:
        recommendation_status = "uncertain"

    ties: list[str] = []
    tied_locations: list[dict[str, str]] = []
    for row in location_results:
        for other_id in row.get("identical_forecast_with") or []:
            if other_id not in ties:
                ties.append(other_id)
            if row["location"]["id"] not in ties:
                ties.append(row["location"]["id"])
    if ties:
        for row in location_results:
            if row["location"]["id"] in ties:
                tied_locations.append({"id": row["location"]["id"], "name": row["location"]["name"]})
        recommendation_status = "tied" if recommendation_status != "uncertain" else recommendation_status

    reasons: list[str] = []
    activity_notes = {
        "cricket": f"Cricket practice is planned as a continuous {duration_hours}-hour outdoor session at a sports venue when one is selected.",
        "running": f"Running is planned as a continuous {duration_hours}-hour outdoor session. Peaks during the run are shown. This is not a street route.",
        "walking": f"Walking compares flexible start times and nearby venues for a {duration_hours}-hour outdoor period.",
        "event": f"The outdoor event is planned as a continuous {duration_hours}-hour window. A later postponement is labelled separately if it falls outside the selected range.",
        "other": f"The outdoor activity is planned as a continuous {duration_hours}-hour window.",
    }
    reasons.append(activity_notes.get(activity_type, activity_notes["other"]))

    if comparison_mode == "automatic":
        reasons.append(
            "Automatic comparison looks for the lowest available forecast window without applying a hidden PM2.5 cutoff."
        )
    elif threshold_applied and any_compliant:
        reasons.append(
            "Windows that stay at or below the selected comparison level for the whole activity were preferred across all candidate places."
        )
    elif threshold_applied:
        reasons.append(
            "No complete window at any selected place stays within the comparison level for the whole activity."
        )
        reasons.append("The lowest available windows are shown for comparison only and are not described as safe.")

    if ties:
        reasons.append(
            "Regional forecasts cannot distinguish some candidate venues over the requested period. They are reported as a tie."
        )
        limitations.append("Nearby grounds may share effectively identical CAMS global forecasts.")
    elif recommendation_status == "stronger_supported_alternative":
        reasons.append(
            "A slightly lower forecast was not treated as definitively better because another place had stronger supporting evidence and a similar forecast."
        )
    elif recommendation_status == "uncertain":
        reasons.append(
            "The lowest forecast window is shown as a forecast-based alternative. Supporting evidence is not strong enough for a definitive place recommendation."
        )
    else:
        reasons.append(
            "Among eligible complete windows, the lowest forecast average, then peak, then earliest start was preferred."
        )

    window = winner_window
    history = winner.get("historical_context") or "insufficient_history"
    if history == "within_typical_range":
        reasons.append(
            "Each hour of the recommended window was compared with the typical historical range for that hour."
        )
    elif history == "lower_than_typical":
        reasons.append("The recommended window is lower than the typical historical range for the corresponding hours.")
    elif history == "higher_than_typical":
        reasons.append(
            "At least one hour of the recommended window is higher than the typical historical range; treat the forecast cautiously."
        )
    else:
        reasons.append("Historical context is insufficient to compare the recommendation with typical local patterns.")

    recovery = winner.get("recovery") or {}
    recovery_context = "unknown"
    first_temp = (recovery.get("temporary_windows") or [None])[0]
    first_sustained = recovery.get("first_sustained")
    if first_temp and first_temp.get("followed_by_spike"):
        recovery_context = "temporary_improvement"
        reasons.append("Forecast pollution rises again after a temporary improvement.")
    elif first_sustained:
        recovery_context = "sustained_improvement_forecast"
        reasons.append("Sustained improvement is forecast later in the horizon.")
    elif recovery.get("currently_above_threshold") is False:
        recovery_context = "already_below_threshold"
        reasons.append("Current modelled concentration is already at or below the comparison level.")

    reliability = winner.get("reliability") or {}
    eval_status = winner.get("forecast_evaluation_status") or "insufficient_data"
    if reliability.get("observation_reliability") in {"low", "unavailable"}:
        limitations.append("The selected venue lacks a representative nearby recent observation.")
    if eval_status != "sufficient_data":
        limitations.append("Forecast evaluation data is insufficient.")
    evaluation = winner.get("evaluation") or {}
    bias = evaluation.get("mean_bias")
    under = evaluation.get("underestimation_percentage")
    if eval_status == "sufficient_data" and bias is not None and bias < -3:
        limitations.append("Recent forecasts have tended to underestimate station measurements.")
    if eval_status == "sufficient_data" and under is not None and under >= 60:
        limitations.append("Forecasts underestimated station measurements in most matched hours.")
    if reliability.get("disagreement_warning"):
        limitations.append("Nearby stations disagree substantially.")

    postponement = None
    if allow_postponement and first_sustained and window:
        later_start = first_sustained.get("start")
        outside_range = bool(latest_finish and later_start and str(later_start) > str(window["end"]))
        if (
            later_start
            and later_start > window["end"]
            and first_sustained.get("average_pm25", 999) + 5 < window["average_pm25"]
        ):
            postponement = {
                "suggested": True,
                "reason": "A substantially lower sustained forecast period exists later.",
                "outside_selected_range": outside_range,
                "period": first_sustained,
            }
            reasons.append(
                "Postponement may be considered because a later sustained lower-pollution period is forecast."
                + (" That later period is outside the originally selected time range." if outside_range else "")
            )

    recommended_location_id = None if recommendation_status == "tied" else winner["location"]["id"]
    return {
        "recommended_location_id": recommended_location_id,
        "recommended_location": None if recommendation_status == "tied" else winner["location"],
        "recommended_window": {
            "start": window["start"],
            "end": window["end"],
            "average_pm25": window["average_pm25"],
            "maximum_pm25": window["maximum_pm25"],
            "exposure_proxy": window.get("exposure_proxy"),
            "meets_threshold": window.get("meets_threshold") if threshold_applied else None,
            "hourly_values": window.get("hourly_values"),
            "location_id": window.get("location_id") or winner["location"]["id"],
        },
        "alternatives": [
            {
                "location_id": row["location"]["id"],
                "location_name": row["location"]["name"],
                "start": row["start"],
                "end": row["end"],
                "average_pm25": row["average_pm25"],
                "maximum_pm25": row["maximum_pm25"],
                "meets_threshold": row.get("meets_threshold") if threshold_applied else None,
            }
            for row in ranked_pool[1:5]
        ],
        "observation_reliability": reliability.get("observation_reliability", "unavailable"),
        "forecast_evaluation_status": eval_status,
        "historical_context": history,
        "recovery_context": recovery_context,
        "reasons": reasons,
        "limitations": limitations,
        "ties": ties,
        "tied_locations": tied_locations,
        "recommendation_status": recommendation_status,
        "data_mode": data_mode,
        "threshold_notice": (
            None
            if (not threshold_applied) or any_compliant
            else "No window meets your selected pollution comparison level."
        ),
        "postponement": postponement,
        "station_reliability": reliability,
        "comparison": [
            {
                "location_id": row["location"]["id"],
                "name": row["location"]["name"],
                "best_average_pm25": None if not row.get("best_window") else row["best_window"]["average_pm25"],
                "best_maximum_pm25": None if not row.get("best_window") else row["best_window"]["maximum_pm25"],
                "meets_threshold": None if not row.get("best_window") else row["best_window"].get("meets_threshold"),
                "observation_pm25": (row.get("reliability") or {}).get("pm25"),
                "distance_km": (row.get("reliability") or {}).get("distance_km"),
                "reading_age_minutes": (row.get("reliability") or {}).get("reading_age_minutes"),
                "observation_reliability": (row.get("reliability") or {}).get("observation_reliability"),
                "historical_context": row.get("historical_context"),
                "forecast_evaluation_status": row.get("forecast_evaluation_status"),
                "evidence_rank": _evidence_rank(row),
            }
            for row in location_results
        ],
        "threshold_pm25": threshold_pm25,
        "comparison_mode": comparison_mode,
        "threshold_applied": threshold_applied,
        "decision_rules": {
            "meaningful_forecast_diff_ug_m3": MEANINGFUL_FORECAST_DIFF,
            "identical_forecast_epsilon_ug_m3": IDENTICAL_EPSILON,
            "justification": (
                "Windows are compared across all locations. A threshold, when selected, is applied to the whole duration. "
                "Forecast differences of 5 µg/m³ or less are not treated as a meaningful place ranking because CAMS is about 45 km. "
                "Observation reliability and historical forecast bias can prevent a lower forecast from being called definitively better."
            ),
        },
    }
