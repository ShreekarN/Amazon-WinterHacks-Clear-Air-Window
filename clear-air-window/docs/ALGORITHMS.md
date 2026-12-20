# Algorithms

These are deterministic heuristics. They are not calibrated probabilities and not medical advice.

## Station reliability

Configurable heuristics:

| Rule | Default |
| --- | --- |
| Near | distance ≤ 2 km |
| Moderate | ≤ 5 km |
| Distant | ≤ 10 km |
| Very distant | > 10 km |
| Recent | reading age ≤ 60 minutes |
| Aging | ≤ 180 minutes |
| Stale | ≤ 360 minutes |
| Very stale | > 360 minutes |

Observation reliability:

- **High**: PM2.5 present, distance ≤ 2 km, age ≤ 60 minutes
- **Medium**: distance ≤ 5 km and age ≤ 180 minutes
- **Low**: any other usable reading
- **Unavailable**: missing PM2.5, distance or age

Station disagreement warning: two usable stations differ by more than 30 µg/m³ and more than 30% relative difference, and their timestamps are within 90 minutes.

Search radius starts at 10 km and expands to 25 km if needed (`INITIAL_STATION_RADIUS_METERS`, `MAX_STATION_RADIUS_METERS`).

## Activity-window selection

For each candidate location the engine generates every continuous forecast window of the requested duration inside the selected time range.

- Incomplete windows (any missing hour) are rejected.
- Ranking: lowest average PM2.5, then lowest peak, then earliest start.
- If any window has every hour ≤ the comparison threshold, only those windows are preferred.
- If none meet the threshold, the lowest available window is shown and is **not** described as safe.
- Exposure proxy is the sum of hourly concentrations over the window.

Identical-forecast rule: two venues are treated as indistinguishable when overlapping PM2.5 hours differ by at most `IDENTICAL_FORECAST_EPSILON` (default 0.5 µg/m³) and at least three overlapping hours exist. Spatial-resolution warning is shown because CAMS global is about 45 km.

## Historical statistics

Observations are converted to the selected local timezone (default `Asia/Kolkata`).

- Percentiles use linear interpolation of closest ranks (Hyndman–Fan type 7).
- Hour-of-day buckets need at least 7 distinct local dates to be marked sufficient.
- Heatmap cells need at least 3 distinct dates.
- Missing hours are not filled with zero.
- Coverage is observation count divided by `history_days * 24`, capped at 100%.
- History period must be 7, 30 or 90 days.
- Anomaly label vs the same hour: below p25 = lower than typical; above p75 = higher than typical; otherwise within typical range. Insufficient buckets return `insufficient_history`.

## Recovery detection

Hourly PM2.5 is split into consecutive runs at or below the threshold, and runs above it.

- Below-threshold run shorter than the minimum duration = temporary improvement.
- Below-threshold run of at least 6, 12 or 24 hours = sustained improvement candidate.
- If a below-threshold run is followed by a rise above the threshold, `followed_by_spike` is true.
- If the run continues to the forecast horizon, `end_unknown` is true.
- If current modelled PM2.5 is already at or below the threshold, the app does not claim recovery from an existing episode.

## Forecast evaluation

Only snapshots retrieved **before** the valid hour are eligible. Retrospective forecasts are ignored.

For each valid hour and lead-time bucket (`1-6h`, `6-24h`, `24-48h`, `48-72h`), one snapshot is kept: smallest lead time, then latest retrieval. This prevents duplicate verification samples.

Metrics, using error = forecast − observation:

- MAE = mean absolute error
- RMSE = root mean square error
- Mean bias = mean signed error
- Underestimation percentage = share of pairs where forecast < observation

A bucket or overall result is `sufficient_data` only with at least 24 matched pairs across at least 3 distinct dates. Otherwise metrics are withheld and the status is `insufficient_data`.

## Combined recommendation

1. Analyse each candidate independently: forecast windows, nearest station reliability, history, recovery and evaluation.
2. Sort locations with a complete window by average PM2.5, then peak, then location id.
3. If regional forecasts cannot distinguish venues, report a tie or insufficient differentiation.
4. Attach reliability, history and recovery context as explanations, not as hidden score weights.
5. If postponement is allowed and a later sustained period is at least 5 µg/m³ lower than the recommended window average, suggest considering postponement.
6. Always include the disclaimer that relatively lower pollution is not a guarantee of safe outdoor conditions.
