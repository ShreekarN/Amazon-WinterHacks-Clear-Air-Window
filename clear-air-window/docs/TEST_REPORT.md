# Test report

Date: 17 December 2026. Local Windows machine. Demonstration mode. AWS was not deployed.

## Tests actually executed

Backend:

```text
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v
.\backend\.venv\Scripts\python.exe -m ruff check backend
.\backend\.venv\Scripts\python.exe -m ruff format --check backend
```

Frontend:

```text
npm run test
npm run lint
npm run build
```

Live local checks:

```text
GET http://127.0.0.1:8000/health
GET http://127.0.0.1:5173/
.\backend\.venv\Scripts\python.exe scripts\smoke_test.py
POST /api/v1/recommendations for the three demonstration grounds
GET recovery, history and reliability endpoints
Browser walkthrough of planner, recovery, history, reliability and methodology
```

## Passed tests

- Backend pytest: **35 passed**, 0 failed, 0 skipped.
- Frontend Vitest: **12 passed**, 0 failed.
- Frontend ESLint: passed with `--max-warnings=0`.
- Frontend production build: passed.
- Ruff lint and format: passed.
- Smoke test: passed (`demo-ground-a`, `demo`).
- Health: `"status": "ok"`, `"data_mode": "demo"`, `"storage_backend": "sqlite"`.

Browser observations after the Dwarka fixture correction:

- Demonstration banner visible.
- Planner recommended Yamuna Practice Ground, 17 Dec 20:30–22:30, average 48.0 µg/m³, reliability high.
- Comparison table: Yamuna 1.242 km / 28 min / high; Dwarka 13.405 km / 430 min / low; CP Event Lawn 48.0 µg/m³ forecast with a tie warning.
- Recovery: temporary improvement followed by a spike; sustained improvement 18 hours.
- History: 97.4% coverage, hourly chart and weekly heatmap rendered.
- Reliability: 652 matched samples, MAE 9.319, RMSE 9.382, mean bias −9.319, labelled demonstration fixtures.

## Failed tests

None in the final run.

## Skipped tests

None.

## Unverified functionality

- Live OpenAQ ingestion: no API key was available.
- AWS SAM validate/build/deploy: SAM CLI was not installed.
- Amplify hosting, Lambda Function URLs, DynamoDB in AWS, and EventBridge schedules: not deployed.
- Live forecast evaluation against real archived snapshots: not possible without a deployed ingestion history.

## Live source verification status

- Open-Meteo air quality: verified earlier. A 5-day request returned 120 hours.
- OpenAQ: unverified. See `docs/DATA_SOURCE_CHECK.md`.

## Deployment verification status

Not deployed. No AWS resources were created.
