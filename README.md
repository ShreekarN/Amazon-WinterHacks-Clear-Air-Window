# Clear Air Window

Clear Air Window is an outdoor-activity planner for winter smog. It helps people choose **when** and **where** to go outside by comparing places and hours with station observations, historical patterns, and forecasts.

A place or hour with relatively lower pollution can still be unhealthy. The app compares conditions. It does not certify that outdoor activity is safe.

**Live app:** https://main.d1anw8g8n7whsm.amplifyapp.com/  
**Live API:** https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws/  
**Source:** https://github.com/ShreekarN/Amazon-WinterHacks-Clear-Air-Window

## The problem

During winter smog, pollution changes by the hour and differs from one neighbourhood to the next. A single daily air-quality number does not tell a runner, a cricket team, or an event organiser whether this evening is better than the next few hours, or whether a nearby ground is a better choice.

Clear Air Window is for people planning outdoor activity in and around Delhi-NCR and other cities with public station data:

- runners and walkers choosing a start time and route area
- cricket and other outdoor sports groups choosing a practice ground and session
- organisers of short outdoor events
- anyone who wants to see whether a drop in pollution looks temporary or sustained

## What it does

1. **Activity planner.** Choose cricket, running, walking, or an outdoor event, a duration, and up to three places. The app searches the selected time range and recommends a place and window with relatively lower forecast PM2.5. It also shows the forecast average, the peak, reliability, and alternative windows.
2. **Recovery.** Shows whether pollution is only dipping for a short time or staying lower.
3. **History.** Shows typical hourly and weekly PM2.5 patterns for a place.
4. **Forecast reliability.** Compares earlier forecasts with later station readings, once enough matched hours exist.
5. **Station reliability.** Rates nearby stations by distance and how recent the reading is. If nearby recent stations disagree, the app shows each station’s PM2.5, distance, time, and freshness.

The app keeps three kinds of information separate:

- **station observations** from public monitors
- **historical patterns** calculated from past hourly readings
- **future forecasts** from a regional air-quality model

Times are shown on a 12-hour clock in India Standard Time.

## How a recommendation is made

For each chosen place, the planner looks at every complete forecast window of the requested duration inside the selected time range. Windows that have already ended, or that are missing a forecast hour, are left out.

You can ask for the lowest available pollution, or set a comparison target such as 60 µg/m³. If no window meets that target, the target stays in place and the lowest available windows are shown as alternatives.

When nearby places share the same coarse forecast, the app says that no single location could be reliably distinguished.

## Data sources

- **OpenAQ v3** for nearby station locations, latest PM2.5, and hourly history
- **Open-Meteo Air Quality API**, using the CAMS global model, for hourly PM2.5 and PM10 forecasts
- **OpenStreetMap** map tiles and **Nominatim** place search
- **OSRM** public foot routing for running and walking distance. Routes are geographical. They are not street-level pollution maps.

The OpenAQ key stays on the backend. It is not sent to the browser and it is not stored in this repository.

## AWS

The public app runs in `ap-south-1`.

**AWS open source**

- **AWS SAM** (Serverless Application Model) and the **SAM CLI** define and deploy the backend stack
- **AWS SDK for Python (Boto3)** reads and writes DynamoDB from the Lambda functions

**AWS services**

- **AWS Amplify Hosting** serves the React site
- **AWS Lambda** runs the API, the scheduled observation refresh, and the forecast evaluation jobs
- **Lambda Function URLs** expose the API to the Amplify site
- **Amazon DynamoDB** stores observations, forecast snapshots, and evaluation results
- **Amazon EventBridge** runs the refresh, snapshot, and evaluation schedules
- **AWS CloudFormation** creates the stack from the SAM template
- **AWS IAM** gives each Lambda only the access it needs
- **Amazon CloudWatch Logs** keeps Lambda logs
- **Amazon S3** stores the SAM deployment artifacts

Local development can run without AWS. The backend then uses SQLite, and `DATA_MODE=demo` uses labelled demonstration data.

## Repository layout

```text
clear-air-window/          Application source
  frontend/                React + TypeScript + Vite
  backend/                 FastAPI, with a Lambda adapter
  infrastructure/          AWS SAM template
  docs/                    Architecture, data, API, deploy, and demo notes
README.md                  This file
```

## Run locally

Prerequisites: Python 3.12, Node.js 20 or newer, and npm.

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

For live local data, set `DATA_MODE=live` and `OPENAQ_API_KEY` in `clear-air-window/.env`. Live mode uses the public data sources directly.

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

- CAMS global forecasts for this region are coarse, about 45 km, so nearby places can share the same forecast.
- Station reliability ratings are hackathon heuristics. They are not calibrated probabilities.
- CPCB PM2.5 bands are India 24-hour concentration categories. They are not hourly safety limits and not the overall AQI.
- Forecast evaluation needs matched earlier forecasts and later station readings. A fresh deployment can start with too little matched history.
- Place search uses OpenStreetMap Nominatim. Forecasts describe regional model conditions.
- The public API is open to anyone with the URL. This project is not guaranteed to remain inside the AWS Free Tier.
