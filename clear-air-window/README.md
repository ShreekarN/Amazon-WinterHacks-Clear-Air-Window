# Clear Air Window

Reliability-aware air quality and outdoor activity planner.

Clear Air Window helps people decide **when and where** to go outside during winter smog. It combines five capabilities:

1. Location-based short-term activity planning
2. Temporary versus sustained pollution recovery detection
3. Historical hourly and weekly pollution patterns
4. Evaluation of previous forecasts against later station measurements
5. Monitoring-station reliability from distance and reading freshness

The application distinguishes **station observations**, **historical statistical patterns**, and **future forecasts**. Relatively lower pollution is **not** a guarantee of safe outdoor conditions.

## Architecture

- React + TypeScript + Vite frontend
- FastAPI backend (Mangum adapter for AWS Lambda)
- Local SQLite repository so the app runs without AWS
- AWS target: Lambda Function URLs, DynamoDB, EventBridge, Amplify

See `docs/AWS_SETUP_GUIDE.md` for deployment after local verification. Supporting notes: `docs/ARCHITECTURE.md`, `docs/DATA_SOURCES.md`, `docs/DATA_DICTIONARY.md`, `docs/ALGORITHMS.md`, `docs/API_REFERENCE.md`, `docs/DEMO_GUIDE.md`, `docs/TEST_REPORT.md`, `docs/AWS_DEPLOYMENT.md`, `docs/AWS_CLEANUP.md`, `docs/SPOKEN_WALKTHROUGH.md`.

## Prerequisites

- Python 3.12
- Node.js 22 LTS (or a current Node 20+)
- npm

## Local installation (Windows PowerShell)

From the repository root:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
cd ..
Copy-Item .env.example .env
```

The backend loads the repository-level `.env` file.

Start the API:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

OpenAPI docs: http://localhost:8000/docs

In a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Frontend: http://localhost:5173

## macOS / Linux

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cd ..
cp .env.example .env
cd backend && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

## Demo mode

`DATA_MODE=demo` needs no OpenAQ key and no AWS credentials. The UI shows a **Demonstration data** banner. Fixtures include nearby/recent stations, a distant stale station, missing coverage, forecast ties, 30 days of history, and labelled forecast-evaluation pairs.

## Live mode

Set `DATA_MODE=live` and `OPENAQ_API_KEY` in `.env`. Open-Meteo’s public air-quality API does not need a key for eligible non-commercial use. Live mode never silently falls back to demonstration data.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

```powershell
cd frontend
npm run test
npm run lint
npm run build
```

## AWS

Do not deploy until you are ready. Follow `docs/AWS_SETUP_GUIDE.md`. Default region is `ap-south-1`. Scheduled EventBridge rules stay disabled until you enable them.

## Known limitations

- CAMS global forecasts for India are coarse (about 45 km). Nearby grounds can share identical forecasts.
- Station reliability ratings are hackathon heuristics, not calibrated probabilities.
- Forecast evaluation needs matched historical snapshots; live mode starts with insufficient data.
- A public Lambda Function URL is not authenticated. CORS is not a security boundary.
- The project is not guaranteed to remain inside the AWS Free Tier.
