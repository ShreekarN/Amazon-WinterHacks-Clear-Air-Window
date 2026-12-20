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

Station disagreement warning: two usable stations differ by more than 30 µg/m³ and more than 30% relative difference, and their timestamps are within 90 minutes. Only stations within 5 km and with readings no older than 180 minutes are compared. Stale or temporally incompatible readings are not treated as disagreement between recent stations. When the warning is triggered, the API returns structured disagreement evidence: station name, latest PM2.5, distance, timestamp, reading age, freshness, absolute and relative differences, the primary station and why it was selected, and whether the timestamps were comparable. Distance and freshness remain separate from agreement between stations. If nearby stations disagree, the exact local pollution condition remains uncertain.

Search radius starts at 10 km and expands to 25 km if needed (`INITIAL_STATION_RADIUS_METERS`, `MAX_STATION_RADIUS_METERS`).

## Activity-window selection

For each candidate location the engine generates every continuous forecast window of the requested duration inside the selected time range.

- The first eligible start is rounded **up** to the next forecast hour. A 9:30 request never starts at 9:00.
- Expired forecast hours are excluded.
- Incomplete windows, including any missing hour, are rejected.
- Automatic comparison applies no hidden PM2.5 cutoff.
- Selectable comparison targets reuse CPCB 24-hour upper breakpoints as hourly analytical targets: Good 30, Satisfactory 60, Moderate 90, Poor 120, Very Poor 250 µg/m³. Severe above 250 is a classification only and is not a finite comparison target.
- If a selected comparison target is not met, the target is not relaxed. The lowest available windows are shown as alternatives and are not described as safe.
- If a comparison level is selected, windows that stay at or below that level for the whole duration are preferred **across all candidate locations**, not separately inside each location.
- Ranking among eligible windows: lowest average PM2.5, then lowest peak, then lowest exposure proxy, then earliest start. Location id is not used to invent a winner.
- If no window meets the comparison level at any selected place, the lowest available windows are shown and are **not** described as safe.
- Exposure proxy is the sum of hourly concentrations over the window. It is a comparison metric, not an inhaled dose.

Identical-forecast rule: two venues are treated as indistinguishable when overlapping PM2.5 hours in the requested period differ by at most `IDENTICAL_FORECAST_EPSILON` (default 0.5 µg/m³), at least three overlapping hours exist, and no overlapping hour is missing. Tied places are listed. The app does not pick an arbitrary winner from location id.

## Reliability-aware recommendation

Observation reliability and forecast performance stay separate. There is no combined confidence percentage.

Documented heuristics:

- Forecast differences of 5 µg/m³ or less are not treated as a meaningful place ranking, because CAMS global is about 45 km.
- If the lowest forecast belongs to a weakly supported place and another place has stronger evidence with a similar forecast, the stronger-supported alternative is preferred.
- If supporting evidence is inadequate, the lowest forecast window is shown as a forecast-based alternative and the recommendation is marked uncertain.
- A nearby current station reading is not treated as proof of a forecast several hours or days ahead.

## Historical statistics

Observations are converted to the selected local timezone (default `Asia/Kolkata`).

- Percentiles use linear interpolation of closest ranks (Hyndman–Fan type 7).
- Hour-of-day buckets need at least 7 distinct local dates to be marked sufficient.
- Heatmap cells need at least 3 distinct dates for 30- or 90-day history, and at least 2 distinct dates for a 7-day request. A 7-day request still marks a single weekday observation as limited history.
- Missing hours are not filled with zero.
- Cached observations are restricted to the requested 7, 30 or 90 day period.
- Multiple PM2.5 sensors in the same hour are reduced to the median. Coverage uses unique valid hours, not raw record count.
- History period must be 7, 30 or 90 days.
- The history station is the nearby station with the strongest recent hourly coverage, not merely the first station with any leftover reading.
- Anomaly comparison uses the hour of the observation timestamp, not the clock hour when the page is opened.
- A multi-hour activity window is compared with the historical pattern for each corresponding hour.
- Heatmap colour follows the displayed concentration range. For a 7-day request, a cell needs at least 2 distinct dates before it is treated as more than limited history.

## Recovery detection

Hourly PM2.5 is split into consecutive runs at or below the threshold, and runs above it.

- Below-threshold run shorter than the minimum duration = temporary improvement.
- Below-threshold run of at least 6, 12 or 24 hours = sustained improvement candidate.
- If a below-threshold run is followed by a rise above the threshold, `followed_by_spike` is true.
- If the run continues to the forecast horizon, `end_unknown` is true.
- Missing forecast hours break a period. Separated low hours are not joined into one improvement.
- Expired forecast hours are excluded from upcoming recovery.
- Missing data is reported as unknown, not as confirmed improvement.
- If current modelled PM2.5 is already at or below the threshold, the app does not claim recovery from an existing episode.
- Automatic recovery uses the lowest available forecast hour plus 5 µg/m³. It does not fall back to a hidden 60 µg/m³ cutoff.

## Forecast evaluation

Only snapshots retrieved **before** the valid hour are eligible. Retrospective forecasts are ignored.

For each valid hour and lead-time bucket (`1-6h`, `6-24h`, `24-48h`, `48-72h`), one snapshot is kept: smallest lead time, then latest retrieval. This prevents duplicate verification samples.

Metrics, using error = forecast − observation:

- MAE = mean absolute error
- RMSE = root mean square error
- Mean bias = mean signed error
- Underestimation percentage = share of pairs where forecast < observation

A bucket or overall result is `sufficient_data` only with at least 24 unique matched observation hours across at least 3 distinct dates. Pair counts across lead times are reported separately and do not by themselves satisfy sufficiency.

Charts use one representative forecast per observation hour, sorted by time. The default representative forecast is the shortest lead time, then the latest retrieval.

## Forecast calibration

Calibration is a chronological median residual correction of the regional forecast. It is not a retrained CAMS model and not a custom machine-learning claim.

- Training uses earlier matched hours only. Later hours are held out.
- Calibration is enabled only with at least 48 unique hours, 5 distinct dates, and a held-out MAE improvement of at least 5 percent without worse RMSE.
- If validation fails, the original forecast is retained.
- A calibrated estimate is never labelled as an observation.

## Live request reuse

Repeated live requests reuse cached station discovery, latest readings, recent history and evaluation summaries. Scheduled ingestion still refreshes observations. Live mode does not substitute demonstration data when a provider request fails.

## Combined recommendation

1. Analyse each candidate independently: forecast windows, nearest station reliability, history, recovery and evaluation.
2. Collect complete windows from every candidate location, then apply any selected comparison level across that combined set.
3. If regional forecasts cannot distinguish the leading venues, report a tie and do not name a winning location.
4. Use observation reliability and historical forecast performance to avoid calling a slightly lower but weakly supported forecast definitively better.
5. If postponement is allowed, look for a later complete window of the same duration in the forecast horizon. Suggest postponement when that later window is at least 5 µg/m³ lower, or when a selected comparison target is missed now and met later. A later period outside the originally selected time range is labelled as such. A missing 12-hour recovery period does not by itself hide a later lower activity window.
6. Always include the disclaimer that relatively lower pollution is not a guarantee of safe outdoor conditions.
7. Running and walking recommendations include real pedestrian route distance and duration from OSRM. Those routes are geographical only. Regional CAMS forecasts are not street-level pollution.
8. Outdoor-event spikes are consecutive hourly forecast increases of at least 15 µg/m³ inside the selected time range. Long recovery periods above a comparison level are not treated as event spikes.
9. If two nearby stations share the same name, the API disambiguates them with the station id so disagreement evidence can be read.
