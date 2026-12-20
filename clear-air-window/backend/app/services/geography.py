from __future__ import annotations

import math
from decimal import Decimal


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def distance_rating(distance_km: float | None) -> str:
    if distance_km is None:
        return "unavailable"
    if distance_km <= 2:
        return "Near"
    if distance_km <= 5:
        return "Moderate"
    if distance_km <= 10:
        return "Distant"
    return "Very distant"


def freshness_rating(age_minutes: float | None) -> str:
    if age_minutes is None:
        return "unavailable"
    if age_minutes <= 60:
        return "Recent"
    if age_minutes <= 180:
        return "Aging"
    if age_minutes <= 360:
        return "Stale"
    return "Very stale"


def location_id_from_coords(latitude: float, longitude: float) -> str:
    return f"loc-{latitude:.4f}-{longitude:.4f}"


def model_grid_coords(latitude: float, longitude: float, resolution: float = 0.4) -> tuple[float, float]:
    grid_lat = round(latitude / resolution) * resolution
    grid_lon = round(longitude / resolution) * resolution
    return round(grid_lat, 4), round(grid_lon, 4)


def to_decimal(value: float | int | Decimal | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def from_decimal(value: object) -> object:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, list):
        return [from_decimal(item) for item in value]
    if isinstance(value, dict):
        return {key: from_decimal(item) for key, item in value.items()}
    return value
