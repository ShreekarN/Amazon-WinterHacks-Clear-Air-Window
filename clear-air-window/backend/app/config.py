from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _discover_env_files() -> tuple[str, ...]:
    candidates = [
        REPO_ROOT / ".env",
        BACKEND_ROOT / ".env",
        Path.cwd() / ".env",
    ]
    found: list[str] = []
    for path in candidates:
        if path.is_file():
            found.append(str(path))
    return tuple(found) or (str(REPO_ROOT / ".env"),)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_discover_env_files(),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Clear Air Window"
    app_env: str = "development"
    data_mode: Literal["demo", "live"] = "demo"
    storage_backend: Literal["sqlite", "dynamodb"] = "sqlite"
    sqlite_path: str = "./clear_air_window.db"

    aws_region: str = "ap-south-1"
    dynamodb_table: str = "clear-air-window-data"

    openaq_api_key: str = ""
    openaq_base_url: str = "https://api.openaq.org/v3"
    open_meteo_base_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"

    default_timezone: str = "Asia/Kolkata"
    default_forecast_days: int = 5
    default_history_days: int = 30
    default_threshold_pm25: float = 60.0
    default_recovery_hours: int = 12

    initial_station_radius_meters: int = 10000
    max_station_radius_meters: int = 25000
    max_candidate_locations: int = 3
    max_stations_per_location: int = 5

    http_timeout_seconds: float = 15.0
    http_max_retries: int = 2
    observation_cache_minutes: int = 15
    forecast_cache_minutes: int = 60
    history_cache_minutes: int = 1440

    observation_retention_days: int = 180
    forecast_retention_days: int = 90
    evaluation_retention_days: int = 180

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"
    demo_reference_time: str = ""

    cams_resolution_degrees: float = 0.4
    identical_forecast_epsilon: float = 0.5

    @field_validator("data_mode", "storage_backend", mode="before")
    @classmethod
    def _lower(cls, value: str) -> str:
        return str(value).strip().lower()

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]

    @property
    def sqlite_file(self) -> Path:
        path = Path(self.sqlite_path)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path

    @property
    def is_lambda(self) -> bool:
        import os

        return bool(os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))

    def locations_file(self) -> Path:
        for path in (
            REPO_ROOT / "config" / "demo_locations.json",
            BACKEND_ROOT / "config" / "demo_locations.json",
        ):
            if path.is_file():
                return path
        return BACKEND_ROOT / "config" / "demo_locations.json"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
