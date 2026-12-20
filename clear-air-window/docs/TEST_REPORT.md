# Test report

Date: 20 December 2026. Local Windows machine, then AWS live verification after deployment.

## Tests actually executed

Backend:

```text
.\backend\.venv\Scripts\python.exe -m pytest -q
.\backend\.venv\Scripts\python.exe -m ruff check .
.\backend\.venv\Scripts\python.exe -m ruff format --check .
```

Frontend:

```text
npm run test
npm run lint
npm run build
```

Local demo API checks against `http://127.0.0.1:8000` were executed earlier in this work:

- `GET /health`
- `GET /api/v1/standards`
- `GET /api/v1/locations/search?q=Lodhi`
- `GET /api/v1/history/patterns` for India Gate, 7 days
- `GET /api/v1/reliability`
- `GET /api/v1/recovery`
- `POST /api/v1/recommendations` in automatic mode and custom 60 mode
- 9:30 IST earliest-start alignment
- invalid custom threshold `-5`

Live API checks against `https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws` after the final backend deploy:

- `GET /health`
- `GET /api/v1/config`
- `GET /api/v1/standards` is India CPCB via earlier local/live checks
- `GET /api/v1/locations/search?q=Lodhi Garden Delhi`
- `GET /api/v1/stations/nearby` for India Gate
- `GET /api/v1/history/patterns` for India Gate 7 and 30 days, and Noida Stadium 7 days
- `GET /api/v1/reliability` for India Gate
- `GET /api/v1/recovery` for Lodhi Garden
- `GET /api/v1/forecasts` for India Gate
- `POST /api/v1/recommendations` for one, two and three locations, automatic and custom 60, and a 9:30 IST start on 21 December
- invalid custom threshold `-5`

## Passed tests

- Backend pytest: **55 passed**, 0 failed, 0 skipped.
- Frontend Vitest: **16 passed**, 0 failed.
- Frontend ESLint: passed with `--max-warnings=0`.
- Frontend production build: passed.
- Ruff lint and format: passed.
- SAM build and stack update for `clear-air-window`: succeeded.
- Amplify frontend jobs 6 and 7: `SUCCEED`. Job 7 published `index-B7VKRVn1.js`.

## Issues corrected and covered by regression tests

- Cross-location threshold ranking now prefers a compliant window at another location over a lower average that exceeds the comparison level.
- Automatic comparison no longer applies a hidden threshold.
- Earliest start is rounded up; a 9:30 request does not begin at 9:00.
- Missing forecast hours are rejected in activity windows and break recovery periods.
- Historical queries are date-filtered; coverage uses unique hours.
- Forecast evaluation sufficiency uses unique observation hours rather than lead-time pair counts.
- Reliability can prefer a stronger-supported nearby alternative over a slightly lower but weakly supported forecast.
- Custom PM2.5 input can be cleared and retyped, and invalid values are rejected.
- Changing planner inputs marks the previous recommendation out of date.
- Repeated live requests reuse cached station discovery, latest readings, history and evaluation summaries.
- History now compares the selected history station with the station actually used for the current reading, skipping a closest station whose latest timestamp is unusable.

## Local demo observations

- India Gate 7-day history returned 97.0% coverage and 163 unique hourly observations.
- Demo evaluation reported 167 unique hours and 668 lead-time pairs, and calibration status `validated` on the demonstration fixtures.
- A 9:30 IST request generated earliest eligible window `2026-12-20T07:00:00Z` (12:30 IST), not 09:00 IST.
- Place search returned OpenStreetMap results. Search for the short query `Lodhi` also returned other Indian places named Lodhi; users should type a fuller name such as `Lodhi Garden`.

## Live results after the final deploy

- Health: `data_mode=live`, DynamoDB.
- Automatic two-location recommendation for India Gate and Leisure Valley, Gurugram: HTTP 200 in 22 seconds on a cold cache and 4 seconds on the next request. `comparison_mode=automatic`, `threshold_applied=false`, `recommendation_status=uncertain`.
- Custom 60 three-location walking request: HTTP 200. Lodhi Garden was recommended. India Gate and Connaught Place were reported as tied.
- 21 December 09:30 IST request: earliest generated window started `2026-12-21T04:00:00Z` (09:30 IST). No window started at 09:00 IST.
- Invalid threshold `-5`: HTTP 422.
- India Gate reliability: unique observation hours 37, matched pairs 83, distinct dates 3, MAE 116.714, RMSE 128.25, mean bias −116.714. Calibration status `insufficient_data`, calibration not enabled. Chart series contained 37 hours in chronological order.
- India Gate 30-day history: coverage 98.6%, 710 unique hours, anomaly `within_typical_range` for the measurement hour. History station Air Check; current-reading station Major Dhyan Chand National Stadium, Delhi - DPCC.
- India Gate 7-day history: coverage 98.8%, 166 unique hours. Hour-of-day sufficiency stayed conservative because a 7-day window does not yet contain 7 distinct days for every hour.
- Noida Stadium 7-day history: first request returned `SOURCE_RATE_LIMITED`; a later retry returned coverage 91.7%, 154 unique hours, station Sector-26, Noida.
- Lodhi Garden recovery: current modelled PM2.5 83.6, two temporary windows, no sustained 12-hour window at that check.
- India Gate nearby list still includes obsolete station timestamps from 2018 and 2022. Reliability skipped the closest 2018 reading and used a fresher nearby station.
- Place search for `Lodhi Garden Delhi` returned Lodhi Garden OpenStreetMap results.

## Live checks before this counting fix

- India Gate reliability previously reported 71 matched pairs, MAE 129.617, mean bias −129.617 under the old pair-count method. Those numbers were not reused as calibration offsets.

## Not claimed

- Interactive desktop and mobile browser walkthroughs of every page were not completed in this final pass. The live HTML was confirmed to serve the new frontend bundle, and the live API was exercised directly.
- No accuracy percentage is claimed.
- Live calibration was not enabled because the held-out validation requirements were not met.
- Street-level walking or running routes were not implemented.
