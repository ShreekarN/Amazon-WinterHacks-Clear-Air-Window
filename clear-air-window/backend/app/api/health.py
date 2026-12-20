from fastapi import APIRouter

from app.clock import now_utc, utc_iso
from app.config import get_settings

router = APIRouter()


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "data_mode": settings.data_mode,
        "storage_backend": settings.storage_backend,
        "time": utc_iso(now_utc()),
    }


@router.get("/api/v1/config")
def config() -> dict:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "data_mode": settings.data_mode,
        "default_timezone": settings.default_timezone,
        "default_forecast_days": settings.default_forecast_days,
        "default_history_days": settings.default_history_days,
        "default_threshold_pm25": settings.default_threshold_pm25,
        "default_recovery_hours": settings.default_recovery_hours,
        "max_candidate_locations": settings.max_candidate_locations,
        "spatial_resolution_km": 45,
        "disclaimer": "Relatively lower pollution is not a guarantee of safe outdoor conditions.",
        "pollutant": "pm25",
        "units": "µg/m³",
    }
