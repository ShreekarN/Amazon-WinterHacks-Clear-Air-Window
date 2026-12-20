from __future__ import annotations

from typing import Any

# CPCB National Ambient Air Quality / AQI breakpoints for PM2.5 are defined on
# 24-hour average concentrations. They are not official hourly AQI categories
# and they are not personal medical safety limits.
CPCB_PM25_24H_BANDS: list[dict[str, Any]] = [
    {"id": "good", "label": "Good", "min": 0, "max": 30},
    {"id": "satisfactory", "label": "Satisfactory", "min": 31, "max": 60},
    {"id": "moderate", "label": "Moderate", "min": 61, "max": 90},
    {"id": "poor", "label": "Poor", "min": 91, "max": 120},
    {"id": "very_poor", "label": "Very Poor", "min": 121, "max": 250},
    {"id": "severe", "label": "Severe", "min": 251, "max": None},
]

INDIA_BOUNDS = {"lat_min": 6.0, "lat_max": 37.5, "lon_min": 68.0, "lon_max": 97.5}

# Hourly analytical comparison targets reuse the CPCB 24-hour upper breakpoints.
# Severe has no finite upper breakpoint and is not a comparison target.
COMPARISON_TARGETS = {
    "automatic": None,
    "good": 30.0,
    "satisfactory": 60.0,
    "stricter": 60.0,
    "moderate": 90.0,
    "poor": 120.0,
    "very_poor": 250.0,
}


def in_india(latitude: float, longitude: float) -> bool:
    return (
        INDIA_BOUNDS["lat_min"] <= latitude <= INDIA_BOUNDS["lat_max"]
        and INDIA_BOUNDS["lon_min"] <= longitude <= INDIA_BOUNDS["lon_max"]
    )


def cpcb_pm25_category(average_24h: float | None) -> dict[str, Any] | None:
    if average_24h is None:
        return None
    value = float(average_24h)
    if value <= 30:
        band = CPCB_PM25_24H_BANDS[0]
    elif value <= 60:
        band = CPCB_PM25_24H_BANDS[1]
    elif value <= 90:
        band = CPCB_PM25_24H_BANDS[2]
    elif value <= 120:
        band = CPCB_PM25_24H_BANDS[3]
    elif value <= 250:
        band = CPCB_PM25_24H_BANDS[4]
    else:
        band = CPCB_PM25_24H_BANDS[5]
    return {
        **band,
        "average_24h_pm25": round(value, 2),
        "units": "µg/m³",
        "basis": "cpcb_pm25_24h_concentration_breakpoints",
        "not_overall_aqi": True,
        "note": (
            "This is a PM2.5-only 24-hour concentration category from CPCB breakpoints. "
            "It is not the official overall AQI, which can depend on other pollutants, "
            "and it is not an hourly personal safety limit."
        ),
    }


def resolve_comparison_target(comparison_mode: str | None, threshold_pm25: float | None) -> tuple[str, float | None]:
    mode = (comparison_mode or "automatic").strip().lower()
    if mode == "automatic":
        return "automatic", None
    if mode in COMPARISON_TARGETS:
        return mode, COMPARISON_TARGETS[mode]
    if mode == "custom":
        return "custom", threshold_pm25
    return mode, threshold_pm25


def standards_payload(latitude: float | None = None, longitude: float | None = None) -> dict[str, Any]:
    india = True if latitude is None or longitude is None else in_india(latitude, longitude)
    return {
        "supported_region": "India" if india else "outside_india",
        "standard_name": "CPCB PM2.5 24-hour concentration breakpoints" if india else None,
        "bands": CPCB_PM25_24H_BANDS if india else [],
        "units": "µg/m³",
        "limitations": [
            "CPCB PM2.5 breakpoints are defined for 24-hour averages in India.",
            "They are not official hourly AQI categories and not personal safety limits.",
            "A PM2.5-only category is not the overall official AQI.",
            *(
                []
                if india
                else [
                    "This location is outside the documented India CPCB coverage. "
                    "Indian categories are not presented as universally applicable."
                ]
            ),
        ],
    }
