from __future__ import annotations

from typing import Any


def combine_recommendation(
    *,
    location_results: list[dict[str, Any]],
    threshold_pm25: float,
    allow_postponement: bool,
    data_mode: str,
    activity_type: str = "other",
    duration_hours: int = 2,
) -> dict[str, Any]:
    valid = [row for row in location_results if row.get("best_window")]
    reasons: list[str] = []
    limitations: list[str] = [
        "Relatively lower forecast pollution is not a guarantee of safe outdoor conditions.",
        "Observations, historical patterns and forecasts are different evidence types and are reported separately.",
    ]
    if not valid:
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
            "data_mode": data_mode,
            "threshold_notice": None,
            "postponement": None,
        }

    valid.sort(
        key=lambda row: (
            row["best_window"]["average_pm25"],
            row["best_window"]["maximum_pm25"],
            row["location"]["id"],
        )
    )
    winner = valid[0]
    ties: list[str] = []
    for row in location_results:
        for other_id in row.get("identical_forecast_with") or []:
            if other_id not in ties:
                ties.append(other_id)
            if row["location"]["id"] not in ties:
                ties.append(row["location"]["id"])

    activity_notes = {
        "cricket": f"Cricket practice is planned as a continuous {duration_hours}-hour outdoor session.",
        "running": f"Running is planned as a continuous {duration_hours}-hour outdoor session. This is a time-and-place comparison, not a street route.",
        "walking": f"Walking is planned as a continuous {duration_hours}-hour outdoor session.",
        "event": f"The outdoor event is planned as a continuous {duration_hours}-hour window.",
        "other": f"The outdoor activity is planned as a continuous {duration_hours}-hour window.",
    }
    reasons.append(activity_notes.get(activity_type, activity_notes["other"]))

    if ties:
        reasons.append(
            "Regional forecasts cannot distinguish some candidate venues; the comparison is reported as a tie or insufficient forecast differentiation."
        )
        limitations.append("Nearby grounds may share effectively identical CAMS global forecasts.")
    else:
        reasons.append("Lowest average forecast concentration among valid windows.")

    window = winner["best_window"]
    if not window.get("meets_threshold"):
        reasons.append("No window meets your selected pollution threshold.")
        reasons.append("The lowest available window is shown for comparison only and is not described as safe.")

    history = winner.get("historical_context") or "insufficient_history"
    if history == "within_typical_range":
        reasons.append("The recommended window is within the typical historical range for that hour.")
    elif history == "lower_than_typical":
        reasons.append("The recommended window is lower than the typical historical range for that hour.")
    elif history == "higher_than_typical":
        reasons.append(
            "The recommended window is higher than the typical historical range; treat the forecast cautiously."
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
        reasons.append("Current modelled concentration is already at or below the analytical threshold.")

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
        if (
            later_start
            and later_start > window["end"]
            and first_sustained.get("average_pm25", 999) + 5 < window["average_pm25"]
        ):
            postponement = {
                "suggested": True,
                "reason": "A substantially lower sustained forecast period exists later in the horizon.",
                "period": first_sustained,
            }
            reasons.append(
                "Postponement may be considered because a later sustained lower-pollution period is forecast."
            )

    return {
        "recommended_location_id": winner["location"]["id"],
        "recommended_location": winner["location"],
        "recommended_window": {
            "start": window["start"],
            "end": window["end"],
            "average_pm25": window["average_pm25"],
            "maximum_pm25": window["maximum_pm25"],
            "exposure_proxy": window["exposure_proxy"],
            "meets_threshold": window["meets_threshold"],
            "hourly_values": window.get("hourly_values"),
        },
        "alternatives": winner.get("alternatives") or [],
        "observation_reliability": reliability.get("observation_reliability", "unavailable"),
        "forecast_evaluation_status": eval_status,
        "historical_context": history,
        "recovery_context": recovery_context,
        "reasons": reasons,
        "limitations": limitations,
        "ties": ties,
        "data_mode": data_mode,
        "threshold_notice": (
            None if window.get("meets_threshold") else "No window meets your selected pollution threshold."
        ),
        "postponement": postponement,
        "station_reliability": reliability,
        "comparison": [
            {
                "location_id": row["location"]["id"],
                "name": row["location"]["name"],
                "best_average_pm25": None if not row.get("best_window") else row["best_window"]["average_pm25"],
                "best_maximum_pm25": None if not row.get("best_window") else row["best_window"]["maximum_pm25"],
                "observation_pm25": (row.get("reliability") or {}).get("pm25"),
                "distance_km": (row.get("reliability") or {}).get("distance_km"),
                "reading_age_minutes": (row.get("reliability") or {}).get("reading_age_minutes"),
                "observation_reliability": (row.get("reliability") or {}).get("observation_reliability"),
                "historical_context": row.get("historical_context"),
                "forecast_evaluation_status": row.get("forecast_evaluation_status"),
            }
            for row in location_results
        ],
        "threshold_pm25": threshold_pm25,
    }
