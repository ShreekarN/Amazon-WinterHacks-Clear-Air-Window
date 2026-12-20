from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.clock import hour_ceil, now_utc, parse_iso, utc_iso
from app.config import get_settings
from app.data_access import (
    evaluation_for_station,
    forecast_for_location,
    latest_for_station,
    load_presets,
    model_cell,
    nearby_payload,
    station_with_hourly_history,
)
from app.errors import AppError
from app.services.activity_planning import activity_plan, later_window_postponement
from app.services.activity_windows import best_windows, forecasts_effectively_identical, generate_windows
from app.services.forecast_calibration import calibrate_forecast_value
from app.services.historical_patterns import analyse_history, anomaly_label, window_historical_context
from app.services.pollution_standards import resolve_comparison_target, standards_payload
from app.services.recommendation_engine import combine_recommendation
from app.services.recovery_detection import detect_recovery, recovery_comparison_threshold
from app.services.route_planning import plan_activity_routes
from app.services.station_reliability import assess_location


def validate_timezone(name: str) -> str:
    try:
        ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise AppError("INVALID_TIMEZONE", "The supplied timezone is not valid.", 422) from exc
    return name


def current_observations(latitude: float, longitude: float) -> dict[str, Any]:
    payload = nearby_payload(latitude, longitude)
    return {
        "latitude": latitude,
        "longitude": longitude,
        "stations": payload["stations"],
        "data_mode": get_settings().data_mode,
        "data_type": "observation",
        "note": "Station measurements are not interchangeable with regional forecasts.",
    }


def forecasts_payload(latitude: float, longitude: float, location_id: str | None = None) -> dict[str, Any]:
    forecast = forecast_for_location(latitude, longitude, location_id)
    records = [row for row in forecast["records"] if row["pollutant"] == "pm25"]
    return {
        **{k: v for k, v in forecast.items() if k != "records"},
        "hourly": records,
        "pm10": [row for row in forecast["records"] if row["pollutant"] == "pm10"],
        "spatial_resolution_km": 45,
        "note": "Forecast values are regional model estimates. Nearby venues may share the same grid cell.",
        "data_mode": get_settings().data_mode,
    }


def history_payload(latitude: float, longitude: float, days: int, timezone_name: str) -> dict[str, Any]:
    validate_timezone(timezone_name)
    nearby = nearby_payload(latitude, longitude)
    stations = nearby["stations"]
    if not stations:
        return {
            "status": "insufficient_data",
            "message": "No monitoring station was found for historical analysis.",
            "data_mode": get_settings().data_mode,
        }
    station, observations = station_with_hourly_history(stations, "pm25", days, latitude=latitude, longitude=longitude)
    if station is None:
        return {
            "status": "insufficient_data",
            "message": "No monitoring station was found for historical analysis.",
            "data_mode": get_settings().data_mode,
        }
    period_end = now_utc()
    period_start = period_end - timedelta(days=days)
    summary = analyse_history(
        observations,
        timezone_name=timezone_name,
        history_days=days,
        period_start=period_start,
        period_end=period_end,
    )
    latest = latest_for_station(str(station["station_id"]))
    pm25 = next((row for row in latest if row["pollutant"] == "pm25"), None)
    anomaly = "insufficient_history"
    compared_hour = None
    if pm25 and pm25.get("measurement_timestamp"):
        observed_local = parse_iso(str(pm25["measurement_timestamp"])).astimezone(ZoneInfo(timezone_name))
        compared_hour = observed_local.hour
        hour_stats = next((row for row in summary["hourly"] if row["hour_of_day"] == compared_hour), None)
        anomaly = anomaly_label(pm25.get("value_ug_m3"), hour_stats)
    assessment = assess_location(
        latitude=latitude,
        longitude=longitude,
        stations=stations,
        observations_by_station=nearby["observations"],
        forecast_age_minutes=None,
        forecast_evaluation_status="insufficient_data",
        spatial_resolution_warning=False,
    )
    current_station_id = assessment.get("station_id")
    summary.update(
        {
            "station": station,
            "anomaly": anomaly,
            "anomaly_hour_local": compared_hour,
            "current_observation": pm25,
            "current_observation_station_id": None if not station else station.get("station_id"),
            "nearest_current_station_id": current_station_id,
            "nearest_current_station_name": assessment.get("station_name"),
            "history_station_differs_from_nearest": bool(
                current_station_id and station and str(current_station_id) != str(station.get("station_id"))
            ),
            "standards": standards_payload(latitude, longitude),
            "data_mode": get_settings().data_mode,
            "labelled_demonstration": get_settings().data_mode == "demo",
        }
    )
    return summary


def recovery_payload(
    latitude: float,
    longitude: float,
    threshold_pm25: float | None,
    minimum_recovery_hours: int,
    location_id: str | None = None,
    comparison_mode: str | None = None,
) -> dict[str, Any]:
    forecast = forecast_for_location(latitude, longitude, location_id)
    pm25 = [row for row in forecast["records"] if row["pollutant"] == "pm25"]
    selected = None if (comparison_mode or "").lower() == "automatic" else threshold_pm25
    resolved = recovery_comparison_threshold(pm25, selected)
    if resolved is None:
        result = {
            "current_pm25": None,
            "currently_above_threshold": None,
            "temporary_windows": [],
            "sustained_windows": [],
            "upcoming_spikes": [],
            "unknown_periods": [],
            "first_sustained": None,
            "horizon_end": None,
            "threshold_pm25": None,
            "minimum_recovery_hours": minimum_recovery_hours,
            "summary": "No upcoming hourly forecast values were available for recovery analysis.",
            "limitations": ["No upcoming hourly forecast values were available for recovery analysis."],
            "hourly": [],
        }
    else:
        result = detect_recovery(
            pm25,
            threshold_pm25=resolved,
            minimum_recovery_hours=minimum_recovery_hours,
            comparison_mode=comparison_mode,
        )
        result["threshold_pm25"] = resolved
    result.update(
        {
            "location_id": forecast["location_id"],
            "model_latitude": forecast["model_latitude"],
            "model_longitude": forecast["model_longitude"],
            "retrieved_at": forecast["retrieved_at"],
            "source": forecast["source"],
            "data_mode": get_settings().data_mode,
            "data_type": "forecast",
        }
    )
    return result


def evaluation_for_nearby(stations: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    fallback_station = None
    fallback_eval: dict[str, Any] | None = None
    for station in stations[:5]:
        result = evaluation_for_station(station)
        if (result.get("unique_observation_hours") or 0) <= 0 and not result.get("chart_series"):
            continue
        if fallback_station is None:
            fallback_station, fallback_eval = station, result
        if result.get("status") == "sufficient_data" and (result.get("unique_observation_hours") or 0) > 0:
            return station, result
    if fallback_station and fallback_eval:
        return fallback_station, fallback_eval
    return (
        stations[0] if stations else None,
        {
            "status": "insufficient_data",
            "message": "Forecast evaluation is collecting data. Insufficient matched historical forecasts are currently available.",
        },
    )


def reliability_payload(latitude: float, longitude: float) -> dict[str, Any]:
    nearby = nearby_payload(latitude, longitude)
    forecast = forecast_for_location(latitude, longitude)
    age = (
        now_utc() - __import__("app.clock", fromlist=["parse_iso"]).parse_iso(forecast["retrieved_at"])
    ).total_seconds() / 60
    nearest = nearby["stations"][0] if nearby["stations"] else None
    station, evaluation = evaluation_for_nearby(nearby["stations"])
    if nearest and station and nearest.get("station_id") != station.get("station_id"):
        evaluation["history_station_note"] = (
            f"Forecast checks use {station.get('name')} because that nearby station has usable history "
            f"and earlier forecast comparisons."
        )
    assessment = assess_location(
        latitude=latitude,
        longitude=longitude,
        stations=nearby["stations"],
        observations_by_station=nearby["observations"],
        forecast_age_minutes=round(age, 1),
        forecast_evaluation_status=evaluation.get("status", "insufficient_data"),
        spatial_resolution_warning=True,
    )
    calibration = evaluation.get("calibration") or {}
    if calibration.get("enabled") and calibration.get("residual_ug_m3") is not None:
        residual = float(calibration["residual_ug_m3"])
        evaluation = {
            **evaluation,
            "chart_series": [dict(row) for row in evaluation.get("chart_series") or []],
            "matched_pairs": [dict(row) for row in evaluation.get("matched_pairs") or []],
            "buckets": [
                {**bucket, "matched_pairs": [dict(row) for row in bucket.get("matched_pairs") or []]}
                for bucket in evaluation.get("buckets") or []
            ],
        }

        def _with_calibrated(rows: list[dict[str, Any]] | None) -> None:
            for pair in rows or []:
                if pair.get("forecast") is not None:
                    pair["calibrated"] = round(max(0.0, float(pair["forecast"]) + residual), 2)

        _with_calibrated(evaluation.get("chart_series"))
        _with_calibrated(evaluation.get("matched_pairs"))
        for bucket in evaluation.get("buckets") or []:
            _with_calibrated(bucket.get("matched_pairs"))
    return {
        "assessment": assessment,
        "evaluation": evaluation,
        "stations": nearby["stations"],
        "forecast_meta": {
            "model_latitude": forecast["model_latitude"],
            "model_longitude": forecast["model_longitude"],
            "retrieved_at": forecast["retrieved_at"],
            "source": forecast["source"],
        },
        "data_mode": get_settings().data_mode,
    }


def analyse_location(
    location: dict[str, Any],
    *,
    duration_hours: int,
    earliest_start: datetime,
    latest_finish: datetime,
    threshold_pm25: float | None,
    minimum_recovery_hours: int,
    timezone_name: str,
    history_days: int,
    comparison_mode: str = "automatic",
) -> dict[str, Any]:
    lat = float(location["latitude"])
    lon = float(location["longitude"])
    loc_id = location["id"]
    forecast = forecast_for_location(lat, lon, loc_id)
    pm25 = [row for row in forecast["records"] if row["pollutant"] == "pm25"]
    windows = generate_windows(
        location_id=loc_id,
        forecasts=pm25,
        duration_hours=duration_hours,
        earliest_start=earliest_start,
        latest_finish=latest_finish,
        threshold_pm25=threshold_pm25,
    )
    selected = best_windows(windows, 4, threshold_applied=threshold_pm25 is not None)
    nearby = nearby_payload(lat, lon)
    station, history_rows = station_with_hourly_history(
        nearby["stations"], "pm25", history_days, latitude=lat, longitude=lon
    )
    _eval_station, evaluation = evaluation_for_nearby(nearby["stations"])
    age = (
        now_utc() - __import__("app.clock", fromlist=["parse_iso"]).parse_iso(forecast["retrieved_at"])
    ).total_seconds() / 60
    reliability = assess_location(
        latitude=lat,
        longitude=lon,
        stations=nearby["stations"],
        observations_by_station=nearby["observations"],
        forecast_age_minutes=round(age, 1),
        forecast_evaluation_status=evaluation.get("status", "insufficient_data"),
        spatial_resolution_warning=False,
    )
    history = {"hourly": [], "warning": "No station history available."}
    historical_context = "insufficient_history"
    if station:
        observations = history_rows
        history = analyse_history(observations, timezone_name=timezone_name, history_days=history_days)
        if selected:
            historical_context = window_historical_context(
                selected[0].get("hourly_values") or [],
                history.get("hourly") or [],
                timezone_name,
            )
    recovery_threshold = recovery_comparison_threshold(pm25, threshold_pm25)
    if recovery_threshold is None:
        recovery = {
            "current_pm25": None,
            "currently_above_threshold": None,
            "temporary_windows": [],
            "sustained_windows": [],
            "upcoming_spikes": [],
            "unknown_periods": [],
            "first_sustained": None,
            "hourly": [],
        }
    else:
        recovery = detect_recovery(
            pm25,
            threshold_pm25=recovery_threshold,
            minimum_recovery_hours=minimum_recovery_hours,
            activity_start=earliest_start,
            activity_end=latest_finish,
            comparison_mode=comparison_mode,
        )
        recovery["threshold_pm25"] = recovery_threshold
    calibration = (evaluation or {}).get("calibration") or {}
    calibrated_hourly = []
    if calibration.get("enabled"):
        for row in pm25:
            calibrated = calibrate_forecast_value(row.get("value_ug_m3"), calibration)
            calibrated_hourly.append({**row, "calibrated_pm25": calibrated, "data_type": "calibrated_estimate"})
    return {
        "location": location,
        "forecast": {
            "retrieved_at": forecast["retrieved_at"],
            "model_latitude": forecast["model_latitude"],
            "model_longitude": forecast["model_longitude"],
            "model_domain": forecast["model_domain"],
            "source": forecast["source"],
            "hourly": pm25,
            "calibrated_hourly": calibrated_hourly,
            "calibration_status": calibration.get("status", "insufficient_data"),
        },
        "windows": windows,
        "best_window": selected[0] if selected else None,
        "alternatives": selected[1:4],
        "threshold_met": any(row["meets_threshold"] for row in windows),
        "reliability": reliability,
        "history": history,
        "historical_context": historical_context,
        "recovery": recovery,
        "evaluation": evaluation,
        "forecast_evaluation_status": evaluation.get("status", "insufficient_data"),
        "stations": nearby["stations"],
        "history_station": station,
        "model_cell": model_cell(lat, lon),
        "comparison_mode": comparison_mode,
    }


def recommend(request: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    timezone_name = validate_timezone(request["timezone"])
    earliest = request["earliest_start"]
    latest = request["latest_finish"]
    now = now_utc()
    if latest <= now:
        raise AppError(
            "INVALID_TIME_RANGE",
            "The selected finish time is already in the past. Choose a later finish time.",
            422,
        )
    if earliest >= latest:
        raise AppError("INVALID_TIME_RANGE", "Earliest start must be before latest finish.", 422)
    max_finish = hour_ceil(now) + timedelta(days=settings.default_forecast_days)
    if earliest > max_finish:
        raise AppError(
            "INSUFFICIENT_FORECAST_DATA",
            "A complete activity window could not be calculated.",
            422,
            {"reason": "Requested window is outside the available forecast horizon."},
        )
    comparison_mode, threshold = resolve_comparison_target(
        request.get("comparison_mode") or "automatic",
        request.get("threshold_pm25"),
    )
    location_results = []
    for location in request["locations"]:
        location_results.append(
            analyse_location(
                location,
                duration_hours=request["duration_hours"],
                earliest_start=earliest,
                latest_finish=min(latest, max_finish) if latest.tzinfo else latest,
                threshold_pm25=threshold,
                minimum_recovery_hours=request["minimum_recovery_hours"],
                timezone_name=timezone_name,
                history_days=request.get("history_days", 30),
                comparison_mode=comparison_mode,
            )
        )

    for i, left in enumerate(location_results):
        identical_with = []
        for j, right in enumerate(location_results):
            if i == j:
                continue
            same_cell = left["model_cell"] == right["model_cell"]
            same_series = forecasts_effectively_identical(
                left["forecast"]["hourly"],
                right["forecast"]["hourly"],
                settings.identical_forecast_epsilon,
                start=earliest,
                end=latest,
            )
            if same_cell or same_series:
                identical_with.append(right["location"]["id"])
                left["reliability"]["spatial_resolution_warning"] = True
        left["identical_forecast_with"] = identical_with
        left["forecast_identical_to_winner"] = bool(identical_with)

    if not any(row.get("best_window") for row in location_results):
        raise AppError(
            "INSUFFICIENT_FORECAST_DATA",
            "A complete activity window could not be calculated.",
            422,
        )

    combined = combine_recommendation(
        location_results=location_results,
        threshold_pm25=threshold,
        allow_postponement=request["allow_postponement"],
        data_mode=settings.data_mode,
        activity_type=request.get("activity_type") or "other",
        duration_hours=int(request.get("duration_hours") or 2),
        comparison_mode=comparison_mode,
        earliest_start=earliest,
        latest_finish=latest,
    )
    presets = []
    try:
        presets = list(load_presets().get("presets") or [])
    except FileNotFoundError:
        presets = []
    combined["locations"] = location_results
    combined["activity_type"] = request["activity_type"]
    combined["duration_hours"] = request["duration_hours"]
    combined["activity_plan"] = activity_plan(
        activity_type=request.get("activity_type") or "other",
        duration_hours=int(request.get("duration_hours") or 2),
        location_results=location_results,
        earliest_start=earliest,
        latest_finish=latest,
        threshold_pm25=threshold,
        presets=presets,
    )
    origin = combined.get("recommended_location") or (request["locations"][0] if request["locations"] else None)
    combined["activity_plan"]["routes"] = plan_activity_routes(
        activity_type=request.get("activity_type") or "other",
        locations=request["locations"],
        suggested_venues=combined["activity_plan"].get("suggested_venues") or [],
        preferred_route_km=request.get("preferred_route_km"),
        origin=origin,
    )
    combined["activity_plan"]["venue_routes"] = [
        {
            "origin_name": route.get("origin_name"),
            "destination_name": route.get("destination_name"),
            "status": route.get("status"),
            "distance_km": None if route.get("distance_m") is None else round(float(route["distance_m"]) / 1000, 2),
            "duration_min": None if route.get("duration_s") is None else round(float(route["duration_s"]) / 60),
            "distance_gap_km": route.get("distance_gap_km"),
        }
        for route in combined["activity_plan"]["routes"]
    ]
    if request.get("allow_postponement"):
        postponement = later_window_postponement(
            location_results=location_results,
            recommended_window=combined.get("recommended_window"),
            duration_hours=int(request.get("duration_hours") or 2),
            threshold_pm25=threshold,
            latest_finish=latest,
            comparison_mode=comparison_mode,
        )
        combined["postponement"] = postponement
        if postponement and postponement.get("suggested"):
            reason = "Postponement may be considered because a later lower-pollution window is forecast."
            if postponement.get("outside_selected_range"):
                reason += " That later period is outside the originally selected time range."
            if reason not in combined["reasons"]:
                combined["reasons"].append(reason)
    combined["generated_at"] = utc_iso(now_utc())
    combined["refresh_seconds"] = 300
    combined["standards"] = standards_payload(
        float(request["locations"][0]["latitude"]),
        float(request["locations"][0]["longitude"]),
    )
    combined["disclaimer"] = (
        "This recommendation identifies relatively lower forecast pollution. It is not a medical safety guarantee."
    )
    return combined
