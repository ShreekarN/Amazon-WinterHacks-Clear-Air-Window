# Clear Air Window

Reliability-aware air quality and outdoor activity planner for WinterHacks.

Clear Air Window helps people decide **when and where** to go outside during winter smog. It compares places and hours using station observations, historical patterns, and forecasts. Relatively lower pollution is **not** a guarantee of safe outdoor conditions.

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/  
**Live API:** https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws/

## What it does

1. **Activity planner** — finds a lower-pollution window for cricket, running, walking, or an outdoor event, and can compare nearby places.
2. **Recovery** — separates a short dip from a sustained improvement.
3. **History** — shows typical hourly and weekly pollution patterns.
4. **Forecast reliability** — checks earlier forecasts against later station readings.
5. **Station reliability** — rates nearby stations by distance and how recent the reading is.

The app keeps these three kinds of information separate:

- station observations
- historical statistical patterns
- future forecasts

Displayed times use a 12-hour clock in India Standard Time.

## Repository layout

```text
clear-air-window/          Application source
  frontend/                React + TypeScript + Vite
  backend/                 FastAPI, with a Lambda adapter
  docs/                    Architecture, data, API, deploy, and demo notes
README.md                  This file
```

## Run locally

Prerequisites: Python 3.12, Node.js 20+, and npm.

Windows PowerShell, from the repository root:

```powershell
cd clear-air-window/backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
cd ..
Copy-Item .env.example .env
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd clear-air-window/frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open http://localhost:5173. API health check: http://localhost:8000/health. OpenAPI: http://localhost:8000/docs.

macOS / Linux:

```bash
cd clear-air-window/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cd ..
cp .env.example .env
cd backend && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```bash
cd clear-air-window/frontend
cp .env.example .env.local
npm ci
npm run dev
```

`DATA_MODE=demo` needs no OpenAQ key and no AWS credentials. The UI shows a **Demonstration data** banner.

For live local data, set `DATA_MODE=live` and `OPENAQ_API_KEY` in `clear-air-window/.env`. Live mode does not fall back to demonstration data.

## Tests

```powershell
cd clear-air-window/backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .

cd ../frontend
npm run test
npm run lint
npm run build
```

## Documentation

- [Application README](clear-air-window/README.md)
- [Architecture](clear-air-window/docs/ARCHITECTURE.md)
- [Algorithms](clear-air-window/docs/ALGORITHMS.md)
- [API reference](clear-air-window/docs/API_REFERENCE.md)
- [Data sources](clear-air-window/docs/DATA_SOURCES.md)
- [Demo guide](clear-air-window/docs/DEMO_GUIDE.md)
- [AWS setup](clear-air-window/docs/AWS_SETUP_GUIDE.md)
- [Current deployment](clear-air-window/docs/AWS_DEPLOYMENT.md)
- [Cleanup](clear-air-window/docs/AWS_CLEANUP.md)

## Limitations

- Regional forecasts for India are coarse, so nearby places can share the same forecast.
- Station reliability ratings are hackathon heuristics, not calibrated probabilities.
- CPCB PM2.5 bands are India 24-hour concentration categories, not hourly safety limits and not the overall AQI.
- Place search uses OpenStreetMap Nominatim. Forecasts are not street-level pollution.
- The public API is not authenticated. This project is not guaranteed to remain inside the AWS Free Tier.
