from datetime import UTC, datetime, timedelta

from app.clock import utc_iso
from app.services.activity_windows import forecasts_effectively_identical, generate_windows
from app.services.forecast_evaluation import evaluate, lead_bucket, metrics
from app.services.historical_patterns import analyse_history, percentile_linear
from app.services.recommendation_engine import combine_recommendation
from app.services.recovery_detection import detect_recovery


def _hourly(start: datetime, values: list[float | None]) -> list[dict]:
    rows = []
    for idx, value in enumerate(values):
        rows.append(
            {
                "valid_time": utc_iso(start + timedelta(hours=idx)),
                "value_ug_m3": value,
                "pollutant": "pm25",
            }
        )
    return rows


def test_activity_windows_and_missing_hours():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    values = [80, 70, None, 50, 48, 90]
    windows = generate_windows(
        location_id="a",
        forecasts=_hourly(start, values),
        duration_hours=2,
        earliest_start=start,
        latest_finish=start + timedelta(hours=6),
        threshold_pm25=60,
    )
    assert windows
    assert all(None not in [h["pm25"] for h in row["hourly_values"]] for row in windows)
    assert windows[0]["average_pm25"] <= windows[-1]["average_pm25"]


def test_identical_forecasts():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    left = _hourly(start, [50, 51, 52, 53])
    right = _hourly(start, [50.2, 51.1, 52.0, 53.3])
    assert forecasts_effectively_identical(left, right, 0.5)


def test_recovery_temporary_and_sustained():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    values = [90] * 3 + [50] * 4 + [95] * 3 + [40] * 13 + [80]
    result = detect_recovery(_hourly(start, values), threshold_pm25=60, minimum_recovery_hours=12)
    assert result["temporary_windows"]
    assert result["first_sustained"]
    assert result["first_sustained"]["duration_hours"] >= 12
    assert result["temporary_windows"][0]["followed_by_spike"] is True


def test_recovery_horizon_unknown_end():
    start = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
    values = [90, 90] + [40] * 12
    result = detect_recovery(_hourly(start, values), threshold_pm25=60, minimum_recovery_hours=12)
    assert result["first_sustained"]["end_unknown"] is True


def test_percentile_and_history_grouping():
    assert percentile_linear([1, 2, 3, 4], 0.5) == 2.5
    start = datetime(2026, 11, 17, 0, 0, tzinfo=UTC)
    observations = []
    for day in range(14):
        for hour in range(24):
            ts = start + timedelta(days=day, hours=hour)
            observations.append(
                {
                    "pollutant": "pm25",
                    "value_ug_m3": 40 + hour,
                    "measurement_timestamp": utc_iso(ts),
                }
            )
    # Drop some hours to create missing coverage.
    observations = [row for idx, row in enumerate(observations) if idx % 29 != 0]
    summary = analyse_history(
        observations,
        timezone_name="Asia/Kolkata",
        history_days=14,
        period_start=start,
        period_end=start + timedelta(days=14),
    )
    assert any(cell.get("display_median") is not None for cell in summary["heatmap"])
    assert len(summary["hourly"]) == 24
    assert len(summary["weekly"]) == 7
    assert summary["coverage_percentage"] < 100
    assert summary["percentile_method"].startswith("linear")


def test_insufficient_history_bucket():
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    observations = [
        {
            "pollutant": "pm25",
            "value_ug_m3": 55,
            "measurement_timestamp": utc_iso(start + timedelta(hours=i)),
        }
        for i in range(10)
    ]
    summary = analyse_history(
        observations,
        timezone_name="UTC",
        history_days=7,
        period_start=start,
        period_end=start + timedelta(days=7),
    )
    assert any(not row["sufficient"] for row in summary["hourly"])


def test_forecast_metrics_and_leakage():
    assert lead_bucket(3) == "1-6h"
    assert lead_bucket(12) == "6-24h"
    stats = metrics([(50, 60), (70, 60)])
    assert stats["mae"] == 10
    assert stats["rmse"] == 10
    assert stats["mean_bias"] == 0
    assert stats["underestimation_percentage"] == 50
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    snapshots = []
    observations = []
    for i in range(72):
        valid = start + timedelta(hours=i)
        observations.append(
            {
                "pollutant": "pm25",
                "value_ug_m3": 80,
                "measurement_timestamp": utc_iso(valid),
            }
        )
        snapshots.append(
            {
                "retrieved_at": utc_iso(valid - timedelta(hours=3)),
                "valid_time": utc_iso(valid),
                "value_ug_m3": 70,
                "lead_hours": 3,
            }
        )
        # Retrospective snapshot must be ignored.
        snapshots.append(
            {
                "retrieved_at": utc_iso(valid + timedelta(hours=1)),
                "valid_time": utc_iso(valid),
                "value_ug_m3": 10,
                "lead_hours": 3,
            }
        )
        # Duplicate snapshot for same hour/bucket must not double-count.
        snapshots.append(
            {
                "retrieved_at": utc_iso(valid - timedelta(hours=2)),
                "valid_time": utc_iso(valid),
                "value_ug_m3": 72,
                "lead_hours": 2,
            }
        )
    result = evaluate(station_id="s1", pollutant="pm25", snapshots=snapshots, observations=observations)
    bucket = next(row for row in result["buckets"] if row["lead_time_bucket"] == "1-6h")
    assert bucket["sample_count"] == 72
    assert result["status"] == "sufficient_data"
    assert result["mean_bias"] is not None


def test_insufficient_evaluation():
    result = evaluate(station_id="s1", pollutant="pm25", snapshots=[], observations=[])
    assert result["status"] == "insufficient_data"
    assert result["mae"] is None


def test_recommendation_explains_limitations():
    location_results = [
        {
            "location": {"id": "a", "name": "A"},
            "best_window": {
                "start": "2026-12-17T10:00:00Z",
                "end": "2026-12-17T12:00:00Z",
                "average_pm25": 50,
                "maximum_pm25": 55,
                "exposure_proxy": 100,
                "meets_threshold": True,
                "hourly_values": [],
            },
            "alternatives": [],
            "reliability": {
                "observation_reliability": "high",
                "pm25": 70,
                "distance_km": 1.2,
                "reading_age_minutes": 20,
                "disagreement_warning": False,
            },
            "historical_context": "within_typical_range",
            "recovery": {
                "temporary_windows": [{"followed_by_spike": True}],
                "first_sustained": None,
                "currently_above_threshold": True,
            },
            "evaluation": {"mean_bias": -8, "underestimation_percentage": 70},
            "forecast_evaluation_status": "sufficient_data",
            "identical_forecast_with": [],
        }
    ]
    result = combine_recommendation(
        location_results=location_results,
        threshold_pm25=60,
        allow_postponement=True,
        data_mode="demo",
    )
    assert result["recommended_location_id"] == "a"
    assert result["reasons"]
    assert any("not a guarantee" in item for item in result["limitations"])
