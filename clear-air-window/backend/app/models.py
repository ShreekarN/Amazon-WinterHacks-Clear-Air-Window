from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Station(BaseModel):
    station_id: str
    source: str
    name: str
    latitude: float
    longitude: float
    provider: str | None = None
    timezone: str | None = None
    sensor_ids: list[str] = Field(default_factory=list)
    available_pollutants: list[str] = Field(default_factory=list)
    last_checked_at: datetime


class Observation(BaseModel):
    station_id: str
    sensor_id: str
    pollutant: str
    value_ug_m3: float
    measurement_start: datetime | None = None
    measurement_end: datetime
    measurement_timestamp: datetime
    ingested_at: datetime
    latitude: float
    longitude: float
    source: str
    quality_flags: list[str] = Field(default_factory=list)
    data_type: Literal["observation"] = "observation"


class Forecast(BaseModel):
    forecast_id: str
    location_id: str
    requested_latitude: float
    requested_longitude: float
    model_latitude: float
    model_longitude: float
    model_domain: str
    pollutant: str
    value_ug_m3: float
    valid_time: datetime
    retrieved_at: datetime
    model_initialised_at: datetime | None = None
    lead_hours: float
    source: str
    data_type: Literal["forecast"] = "forecast"


class HistoricalPattern(BaseModel):
    station_id: str
    pollutant: str
    history_start: datetime
    history_end: datetime
    local_timezone: str
    hour_of_day: int | None = None
    day_of_week: int | None = None
    median: float | None = None
    mean: float | None = None
    p25: float | None = None
    p75: float | None = None
    sample_count: int
    coverage_percentage: float
    data_type: Literal["historical_summary"] = "historical_summary"


class ForecastEvaluation(BaseModel):
    station_id: str
    model_domain: str
    pollutant: str
    evaluation_period_start: datetime
    evaluation_period_end: datetime
    lead_time_bucket: str
    sample_count: int
    mae: float | None = None
    rmse: float | None = None
    mean_bias: float | None = None
    underestimation_percentage: float | None = None
    status: Literal["sufficient_data", "insufficient_data"]
    evaluated_at: datetime
    notes: list[str] = Field(default_factory=list)
    matched_pairs: list[dict[str, Any]] = Field(default_factory=list)


class ReliabilityAssessment(BaseModel):
    station_id: str | None = None
    station_name: str | None = None
    distance_km: float | None = None
    reading_age_minutes: float | None = None
    distance_rating: str
    freshness_rating: str
    observation_reliability: Literal["high", "medium", "low", "unavailable"]
    forecast_evaluation_status: str
    forecast_age_minutes: float | None = None
    spatial_resolution_warning: bool
    reasons: list[str] = Field(default_factory=list)
    pm25: float | None = None
    measurement_timestamp: datetime | None = None
    disagreement_warning: bool = False
    disagreement_evidence: dict[str, Any] = Field(default_factory=dict)
    neighbouring_stations: list[dict[str, Any]] = Field(default_factory=list)


class LocationIn(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float

    @field_validator("latitude")
    @classmethod
    def lat_ok(cls, value: float) -> float:
        if value < -90 or value > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return value

    @field_validator("longitude")
    @classmethod
    def lon_ok(cls, value: float) -> float:
        if value < -180 or value > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return value


class RecommendationRequest(BaseModel):
    locations: list[LocationIn]
    activity_type: str = "cricket"
    duration_hours: int = 2
    earliest_start: datetime
    latest_finish: datetime
    timezone: str = "Asia/Kolkata"
    threshold_pm25: float | None = None
    comparison_mode: Literal[
        "automatic",
        "good",
        "satisfactory",
        "stricter",
        "moderate",
        "poor",
        "very_poor",
        "custom",
    ] = "automatic"
    minimum_recovery_hours: int = 12
    allow_postponement: bool = True
    history_days: int = 30
    preferred_route_km: float | None = None

    @field_validator("duration_hours")
    @classmethod
    def duration_ok(cls, value: int) -> int:
        if value < 1 or value > 6:
            raise ValueError("Duration must be between 1 and 6 hours")
        return value

    @field_validator("threshold_pm25")
    @classmethod
    def threshold_ok(cls, value: float | None) -> float | None:
        if value is None:
            return value
        if not isinstance(value, int | float) or value != value or value in {float("inf"), float("-inf")}:
            raise ValueError("PM2.5 comparison value must be a finite number")
        if value <= 0 or value > 1000:
            raise ValueError("PM2.5 comparison value must be between 0 and 1000")
        return float(value)

    @field_validator("minimum_recovery_hours")
    @classmethod
    def recovery_ok(cls, value: int) -> int:
        if value not in {6, 12, 24}:
            raise ValueError("Minimum sustained improvement duration must be 6, 12 or 24 hours")
        return value

    @field_validator("history_days")
    @classmethod
    def history_ok(cls, value: int) -> int:
        if value not in {7, 30, 90}:
            raise ValueError("History period must be 7, 30 or 90 days")
        return value

    @field_validator("preferred_route_km")
    @classmethod
    def route_ok(cls, value: float | None) -> float | None:
        if value is None:
            return value
        if value < 1 or value > 30:
            raise ValueError("Preferred running distance must be between 1 and 30 km")
        return float(value)

    @model_validator(mode="after")
    def windows_ok(self) -> RecommendationRequest:
        if not self.locations:
            raise ValueError("At least one candidate location is required")
        if len(self.locations) > 3:
            raise ValueError("A maximum of three candidate locations is allowed")
        if self.earliest_start.tzinfo is None or self.latest_finish.tzinfo is None:
            raise ValueError("Timestamps must be timezone-aware")
        if self.earliest_start >= self.latest_finish:
            raise ValueError("Earliest start must be before latest finish")
        if "comparison_mode" not in self.model_fields_set and self.threshold_pm25 is not None:
            self.comparison_mode = "custom"
        if self.comparison_mode == "automatic":
            self.threshold_pm25 = None
        elif self.comparison_mode == "custom":
            if self.threshold_pm25 is None:
                raise ValueError("A custom PM2.5 comparison value is required unless automatic comparison is selected")
        else:
            from app.services.pollution_standards import COMPARISON_TARGETS

            mapped = COMPARISON_TARGETS.get(self.comparison_mode)
            if mapped is None:
                raise ValueError("The selected pollution comparison target is not supported")
            self.threshold_pm25 = mapped
        return self


class ActivityWindow(BaseModel):
    location_id: str
    start: datetime
    end: datetime
    average_pm25: float
    maximum_pm25: float
    exposure_proxy: float
    hours_above_threshold: int
    hourly_values: list[dict[str, Any]]
    meets_threshold: bool
    rank: int | None = None


class RecoveryPeriod(BaseModel):
    start: datetime
    end: datetime | None
    duration_hours: int
    average_pm25: float
    maximum_pm25: float
    kind: Literal["temporary_improvement", "sustained_improvement"]
    end_unknown: bool = False
    followed_by_spike: bool = False


class DataAvailability(BaseModel):
    observations: bool = True
    forecasts: bool = True
    history: bool = True
    evaluation: bool = True
    messages: list[str] = Field(default_factory=list)
