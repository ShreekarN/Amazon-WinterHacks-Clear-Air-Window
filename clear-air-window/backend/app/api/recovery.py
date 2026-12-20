from fastapi import APIRouter, Query

from app.errors import AppError
from app.services.analysis import recovery_payload

router = APIRouter(prefix="/api/v1")


@router.get("/recovery")
def recovery(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    threshold_pm25: float | None = Query(None, gt=0, le=1000),
    comparison_mode: str | None = Query(None),
    minimum_recovery_hours: int = Query(12),
    location_id: str | None = None,
) -> dict:
    if minimum_recovery_hours not in {6, 12, 24}:
        raise AppError(
            "INVALID_RECOVERY_HOURS", "Minimum sustained improvement duration must be 6, 12 or 24 hours.", 422
        )
    from app.services.pollution_standards import resolve_comparison_target

    if comparison_mode is None and threshold_pm25 is not None:
        comparison_mode = "custom"
    mode, mapped = resolve_comparison_target(comparison_mode or "automatic", threshold_pm25)
    if mode == "automatic":
        target = None
    elif mapped is not None:
        target = mapped
    else:
        target = threshold_pm25
    payload = recovery_payload(
        latitude,
        longitude,
        target,
        minimum_recovery_hours,
        location_id,
        comparison_mode=mode,
    )
    payload["comparison_mode"] = mode or "satisfactory"
    payload["comparison_target_note"] = (
        "This recovery comparison uses the selected CPCB 24-hour PM2.5 breakpoint as an hourly analytical target. "
        "It is not an official hourly AQI category or a safety limit."
        if mode != "automatic"
        else (
            "Automatic recovery looks for periods near the lowest available forecast concentration "
            "(lowest forecast hour plus 5 µg/m³). This is not a CPCB category or a safety limit."
        )
    )
    return payload
