from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol


class ObservationProvider(Protocol):
    def discover_stations(self, latitude: float, longitude: float, radius_meters: int) -> list[dict[str, Any]]: ...

    def latest_observations(self, station_id: str) -> list[dict[str, Any]]: ...

    def hourly_history(
        self,
        station_id: str,
        pollutant: str,
        start: datetime,
        end: datetime,
    ) -> list[dict[str, Any]]: ...


class ForecastProvider(Protocol):
    def hourly_forecast(
        self,
        latitude: float,
        longitude: float,
        forecast_days: int,
    ) -> dict[str, Any]: ...
