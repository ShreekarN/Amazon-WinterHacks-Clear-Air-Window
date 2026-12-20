from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.clock import now_utc, parse_iso
from app.services.geography import distance_rating, freshness_rating, haversine_km


def reading_age_minutes(timestamp: datetime | str | None, now: datetime | None = None) -> float | None:
    if timestamp is None:
        return None
    if isinstance(timestamp, str):
        timestamp = parse_iso(timestamp)
    now = now or now_utc()
    if timestamp > now + timedelta(minutes=30):
        return None
    return max(0.0, (now - timestamp).total_seconds() / 60.0)


def observation_reliability(
    *,
    has_pm25: bool,
    distance_km: float | None,
    age_minutes: float | None,
) -> str:
    if not has_pm25 or distance_km is None or age_minutes is None:
        return "unavailable"
    if distance_km <= 2 and age_minutes <= 60:
        return "high"
    if distance_km <= 5 and age_minutes <= 180:
        return "medium"
    return "low"


def stations_disagree(left: dict[str, Any], right: dict[str, Any]) -> bool:
    a = left.get("pm25")
    b = right.get("pm25")
    if a is None or b is None:
        return False
    ta = left.get("measurement_timestamp")
    tb = right.get("measurement_timestamp")
    if ta and tb:
        age_gap = abs((parse_iso(str(ta)) - parse_iso(str(tb))).total_seconds()) / 60
        if age_gap > 90:
            return False
    absolute = abs(float(a) - float(b))
    relative = absolute / max(abs(float(a)), abs(float(b)), 1.0)
    return absolute > 30 and relative > 0.30


def _latest_pm25(observations: list[dict[str, Any]]) -> dict[str, Any] | None:
    rows = [
        row
        for row in observations
        if row.get("pollutant") == "pm25" and row.get("value_ug_m3") is not None and row.get("measurement_timestamp")
    ]
    if not rows:
        return None
    usable = []
    now = now_utc()
    for row in rows:
        ts = parse_iso(str(row["measurement_timestamp"]))
        if ts > now + timedelta(minutes=30):
            continue
        usable.append(row)
    if not usable:
        return None
    return max(usable, key=lambda row: str(row.get("measurement_timestamp")))


def assess_location(
    *,
    latitude: float,
    longitude: float,
    stations: list[dict[str, Any]],
    observations_by_station: dict[str, list[dict[str, Any]]],
    forecast_age_minutes: float | None,
    forecast_evaluation_status: str,
    spatial_resolution_warning: bool,
) -> dict[str, Any]:
    ranked: list[dict[str, Any]] = []
    for station in stations:
        distance = haversine_km(latitude, longitude, float(station["latitude"]), float(station["longitude"]))
        obs = observations_by_station.get(str(station["station_id"])) or []
        pm25 = _latest_pm25(obs)
        age = reading_age_minutes(pm25.get("measurement_timestamp") if pm25 else None)
        ranked.append(
            {
                "station_id": station["station_id"],
                "station_name": station.get("name"),
                "distance_km": round(distance, 3),
                "distance_rating": distance_rating(distance),
                "reading_age_minutes": None if age is None else round(age, 1),
                "freshness_rating": freshness_rating(age),
                "pm25": None if not pm25 else pm25.get("value_ug_m3"),
                "pm10": next((row.get("value_ug_m3") for row in obs if row.get("pollutant") == "pm10"), None),
                "measurement_timestamp": None if not pm25 else pm25.get("measurement_timestamp"),
                "source": None if not pm25 else pm25.get("source"),
                "latitude": station["latitude"],
                "longitude": station["longitude"],
                "has_pm25_sensor": "pm25" in (station.get("available_pollutants") or ["pm25"]),
            }
        )
    ranked.sort(key=lambda row: (row["distance_km"], row["reading_age_minutes"] or 10**9))
    usable = [row for row in ranked if row["pm25"] is not None and row["reading_age_minutes"] is not None]
    fresh_nearby = [
        row
        for row in usable
        if row["distance_km"] is not None
        and row["reading_age_minutes"] is not None
        and row["distance_km"] <= 5
        and row["reading_age_minutes"] <= 180
    ]
    closest = usable[0] if usable else (ranked[0] if ranked else None)
    nearest = fresh_nearby[0] if fresh_nearby else closest
    reliability = observation_reliability(
        has_pm25=bool(nearest and nearest["pm25"] is not None),
        distance_km=None if not nearest else nearest["distance_km"],
        age_minutes=None if not nearest else nearest["reading_age_minutes"],
    )
    recent_comparable = [
        row for row in usable if row["reading_age_minutes"] is not None and row["reading_age_minutes"] <= 180
    ]
    disagreement = False
    if len(recent_comparable) >= 2:
        disagreement = any(
            stations_disagree(recent_comparable[i], recent_comparable[j])
            for i in range(len(recent_comparable))
            for j in range(i + 1, len(recent_comparable))
        )
    reasons: list[str] = []
    if not nearest or nearest["pm25"] is None:
        reasons.append("No valid nearby PM2.5 station observation is currently available.")
    else:
        if closest and closest["station_id"] != nearest["station_id"]:
            reasons.append(
                f"The closest station ({closest['distance_km']:.2f} km) has a stale or incomplete reading. "
                f"Using a fresher station {nearest['distance_km']:.2f} km away instead."
            )
        reasons.append(
            f"The station used is {nearest['distance_km']:.2f} km away; reading age is "
            f"{nearest['reading_age_minutes']:.0f} minutes."
        )
        if reliability == "low":
            reasons.append("This observation does not meet the High or Medium reliability heuristic.")
        if nearest["distance_km"] > 5:
            reasons.append("The station is distant and may not represent this exact venue.")
        if (nearest["reading_age_minutes"] or 0) > 180:
            reasons.append("The reading is stale.")
        if (nearest["reading_age_minutes"] or 0) <= 60:
            reasons.append("The reading meets the documented recent-freshness heuristic of 60 minutes.")
    if disagreement:
        reasons.append("Nearby recent stations disagree substantially; local conditions are uncertain.")
    if spatial_resolution_warning:
        reasons.append("The regional forecast grid is too coarse to distinguish nearby venues.")
    if forecast_age_minutes is not None and forecast_age_minutes > 180:
        reasons.append("The current forecast snapshot is more than 3 hours old.")
    return {
        "station_id": None if not nearest else nearest["station_id"],
        "station_name": None if not nearest else nearest["station_name"],
        "distance_km": None if not nearest else nearest["distance_km"],
        "reading_age_minutes": None if not nearest else nearest["reading_age_minutes"],
        "distance_rating": "unavailable" if not nearest else nearest["distance_rating"],
        "freshness_rating": "unavailable" if not nearest else nearest["freshness_rating"],
        "observation_reliability": reliability,
        "forecast_evaluation_status": forecast_evaluation_status,
        "forecast_age_minutes": forecast_age_minutes,
        "spatial_resolution_warning": spatial_resolution_warning,
        "reasons": reasons,
        "pm25": None if not nearest else nearest["pm25"],
        "pm10": None if not nearest else nearest.get("pm10"),
        "measurement_timestamp": None if not nearest else nearest["measurement_timestamp"],
        "disagreement_warning": disagreement,
        "neighbouring_stations": ranked[:5],
        "assessment_type": "observation_reliability",
        "not_a_forecast_accuracy_probability": True,
    }
