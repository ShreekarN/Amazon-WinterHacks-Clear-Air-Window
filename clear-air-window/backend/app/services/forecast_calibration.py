from __future__ import annotations

from typing import Any

from app.clock import parse_iso
from app.services.forecast_evaluation import metrics

MIN_UNIQUE_HOURS = 48
MIN_DISTINCT_DATES = 5
MIN_VALIDATION_HOURS = 12
TRAIN_FRACTION = 0.7
MIN_MAE_IMPROVEMENT = 0.05


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def chronological_split(series: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ordered = sorted(series, key=lambda row: row["valid_time"])
    if len(ordered) < 2:
        return ordered, []
    cut = max(1, int(len(ordered) * TRAIN_FRACTION))
    if cut >= len(ordered):
        cut = len(ordered) - 1
    return ordered[:cut], ordered[cut:]


def fit_median_residual(train: list[dict[str, Any]]) -> float | None:
    residuals = [float(row["observation"]) - float(row["forecast"]) for row in train]
    return _median(residuals)


def apply_residual(forecast: float, residual: float) -> float:
    return max(0.0, forecast + residual)


def validate_calibration(series: list[dict[str, Any]]) -> dict[str, Any]:
    """Chronological median-residual calibration. Future observations never correct earlier forecasts."""
    ordered = sorted(series, key=lambda row: row["valid_time"])
    unique_hours = {row["valid_time"] for row in ordered}
    dates = {parse_iso(row["valid_time"]).date() for row in ordered}
    base = {
        "method": "median_residual_bias_correction",
        "enabled": False,
        "status": "insufficient_data",
        "unique_observation_hours": len(unique_hours),
        "distinct_dates": len(dates),
        "train_hours": 0,
        "validation_hours": 0,
        "residual_ug_m3": None,
        "uncorrected": None,
        "calibrated": None,
        "limitations": [
            "Calibration is a local statistical adjustment of the regional forecast, not a new observation.",
            "The CAMS global model is not retrained.",
            "Future station readings are never used to correct earlier forecasts.",
        ],
    }
    if len(unique_hours) < MIN_UNIQUE_HOURS or len(dates) < MIN_DISTINCT_DATES:
        base["reason"] = "Not enough unique matched hours and dates for a chronological calibration check."
        return base

    train, validation = chronological_split(ordered)
    base["train_hours"] = len(train)
    base["validation_hours"] = len(validation)
    if len(validation) < MIN_VALIDATION_HOURS:
        base["reason"] = "The held-out validation period is too short."
        return base

    residual = fit_median_residual(train)
    if residual is None:
        base["reason"] = "Training residuals could not be calculated."
        return base

    uncorrected_pairs = [(float(row["forecast"]), float(row["observation"])) for row in validation]
    calibrated_pairs = [
        (apply_residual(float(row["forecast"]), residual), float(row["observation"])) for row in validation
    ]
    uncorrected = metrics(uncorrected_pairs)
    calibrated = metrics(calibrated_pairs)
    base["residual_ug_m3"] = round(residual, 3)
    base["uncorrected"] = uncorrected
    base["calibrated"] = calibrated
    base["validation_period_start"] = validation[0]["valid_time"]
    base["validation_period_end"] = validation[-1]["valid_time"]
    base["train_period_end"] = train[-1]["valid_time"]

    mae_before = uncorrected["mae"]
    mae_after = calibrated["mae"]
    rmse_before = uncorrected["rmse"]
    rmse_after = calibrated["rmse"]
    improved = (
        mae_before is not None
        and mae_after is not None
        and rmse_before is not None
        and rmse_after is not None
        and mae_after <= mae_before * (1 - MIN_MAE_IMPROVEMENT)
        and rmse_after <= rmse_before
    )
    if not improved:
        base["status"] = "not_beneficial"
        base["reason"] = (
            "Median residual correction did not improve held-out MAE by at least 5 percent without worsening RMSE. "
            "The original regional forecast is retained."
        )
        return base

    base["enabled"] = True
    base["status"] = "validated"
    base["reason"] = (
        "Held-out hours after the training period showed a lower MAE and no worse RMSE after median residual correction."
    )
    return base


def calibrate_forecast_value(value: float | None, calibration: dict[str, Any] | None) -> float | None:
    if value is None or not calibration or not calibration.get("enabled"):
        return None
    residual = calibration.get("residual_ug_m3")
    if residual is None:
        return None
    return round(apply_residual(float(value), float(residual)), 2)
