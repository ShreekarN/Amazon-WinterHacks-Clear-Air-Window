from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.clock import hour_floor, now_utc, utc_iso
from app.config import get_settings
from app.data_access import (
    discover_stations,
    evaluation_for_station,
    forecast_for_location,
    history_for_station,
    latest_for_station,
    station_with_hourly_history,
    model_cell,
    nearby_payload,
)
from app.errors import AppError
from app.services.activity_windows import best_windows, forecasts_effectively_identical, generate_windows
from app.services.historical_patterns import analyse_history, anomaly_label
from app.services.recommendation_engine import combine_recommendation
from app.services.recovery_detection import detect_recovery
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
    stations = discover_stations(latitude, longitude)
    if not stations:
        return {
            "status": "insufficient_data",
            "message": "No monitoring station was found for historical analysis.",
            "data_mode": get_settings().data_mode,
        }
    station, observations = station_with_hourly_history(stations, "pm25", days)
    if station is None:
        return {
            "status": "insufficient_data",
            "message": "No monitoring station was found for historical analysis.",
            "data_mode": get_settings().data_mode,
        }
    summary = analyse_history(observations, timezone_name=timezone_name, history_days=days)
    latest = latest_for_station(str(station["station_id"]))
    pm25 = next((row for row in latest if row["pollutant"] == "pm25"), None)
    local_hour = now_utc().astimezone(ZoneInfo(timezone_name)).hour
    hour_stats = next((row for row in summary["hourly"] if row["hour_of_day"] == local_hour), None)
    summary.update(
        {
            "station": station,
            "anomaly": anomaly_label(None if not pm25 else pm25["value_ug_m3"], hour_stats),
            "current_observation": pm25,
            "data_mode": get_settings().data_mode,
            "labelled_demonstration": get_settings().data_mode == "demo",
        }
    )
    return summary


def recovery_payload(
    latitude: float,
    longitude: float,
    threshold_pm25: float,
    minimum_recovery_hours: int,
    location_id: str | None = None,
) -> dict[str, Any]:
    forecast = forecast_for_location(latitude, longitude, location_id)
    pm25 = [row for row in forecast["records"] if row["pollutant"] == "pm25"]
    result = detect_recovery(
        pm25,
        threshold_pm25=threshold_pm25,
        minimum_recovery_hours=minimum_recovery_hours,
    )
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
        rows = history_for_station(station, "pm25", 14)
        if not rows:
            continue
        result = evaluation_for_station(station)
        if fallback_station is None:
            fallback_station, fallback_eval = station, result
        if result.get("status") == "sufficient_data" and (result.get("sample_count") or 0) > 0:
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
    threshold_pm25: float,
    minimum_recovery_hours: int,
    timezone_name: str,
    history_days: int,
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
    selected = best_windows(windows, 4)
    nearby = nearby_payload(lat, lon)
    station, history_rows = station_with_hourly_history(nearby["stations"], "pm25", history_days)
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
            start_local = (
                __import__("app.clock", fromlist=["parse_iso"])
                .parse_iso(selected[0]["start"])
                .astimezone(ZoneInfo(timezone_name))
            )
            hour_stats = next((row for row in history["hourly"] if row["hour_of_day"] == start_local.hour), None)
            historical_context = anomaly_label(selected[0]["average_pm25"], hour_stats)
    recovery = detect_recovery(
        pm25,
        threshold_pm25=threshold_pm25,
        minimum_recovery_hours=minimum_recovery_hours,
    )
    return {
        "location": location,
        "forecast": {
            "retrieved_at": forecast["retrieved_at"],
            "model_latitude": forecast["model_latitude"],
            "model_longitude": forecast["model_longitude"],
            "model_domain": forecast["model_domain"],
            "source": forecast["source"],
            "hourly": pm25,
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
        "model_cell": model_cell(lat, lon),
    }


def recommend(request: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    timezone_name = validate_timezone(request["timezone"])
    earliest = request["earliest_start"]
    latest = request["latest_finish"]
    horizon_end = hour_floor(now_utc())
    from datetime import timedelta

    max_finish = horizon_end + timedelta(days=settings.default_forecast_days)
    if earliest > max_finish:
        raise AppError(
            "INSUFFICIENT_FORECAST_DATA",
            "A complete activity window could not be calculated.",
            422,
            {"reason": "Requested window is outside the available forecast horizon."},
        )
    location_results = []
    for location in request["locations"]:
        location_results.append(
            analyse_location(
                location,
                duration_hours=request["duration_hours"],
                earliest_start=earliest,
                latest_finish=min(latest, max_finish) if latest.tzinfo else latest,
                threshold_pm25=request["threshold_pm25"],
                minimum_recovery_hours=request["minimum_recovery_hours"],
                timezone_name=timezone_name,
                history_days=request.get("history_days", 30),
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
        threshold_pm25=request["threshold_pm25"],
        allow_postponement=request["allow_postponement"],
        data_mode=settings.data_mode,
        activity_type=request.get("activity_type") or "other",
        duration_hours=int(request.get("duration_hours") or 2),
    )
    combined["locations"] = location_results
    combined["activity_type"] = request["activity_type"]
    combined["duration_hours"] = request["duration_hours"]
    combined["generated_at"] = utc_iso(now_utc())
    combined["refresh_seconds"] = 300
    combined["disclaimer"] = (
        "This recommendation identifies relatively lower forecast pollution. It is not a medical safety guarantee."
    )
    return combined
