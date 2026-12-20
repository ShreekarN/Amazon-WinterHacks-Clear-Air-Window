# Document 1 — AWS setup guide

This guide is the first-time AWS procedure. The current live deployment status is recorded in `docs/AWS_DEPLOYMENT.md`.

Use these **exact names**. The code and SAM template expect them.

| Item | Exact name |
| --- | --- |
| AWS region | `ap-south-1` |
| CloudFormation / SAM stack | `clear-air-window` |
| DynamoDB table | `clear-air-window-data` |
| API Lambda | `clear-air-window-api` |
| Ingestion Lambda | `clear-air-window-ingestion` |
| Evaluation Lambda | `clear-air-window-evaluation` |
| Observation EventBridge rule | `clear-air-window-observation-refresh` |
| Forecast EventBridge rule | `clear-air-window-forecast-snapshots` |
| Evaluation EventBridge rule | `clear-air-window-forecast-evaluation` |
| Amplify app | `clear-air-window` |
| Amplify branch / environment | `main` |
| SAM parameters | `OpenAQApiKey`, `DataMode`, `AllowedOrigins`, `EnableSchedules` |
| Backend env vars | `DATA_MODE`, `STORAGE_BACKEND`, `DYNAMODB_TABLE`, `OPENAQ_API_KEY`, `ALLOWED_ORIGINS` |
| Frontend env var | `VITE_API_BASE_URL` |

Do **not** create API Gateway, Cognito, EC2, or RDS. Do **not** put the OpenAQ key in Amplify or in any `VITE_` variable.

Default first deploy: `DataMode=demo`, `EnableSchedules=false`.

---

## Step 1 — Install tools on your PC

1. Install AWS CLI v2: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
2. Install AWS SAM CLI: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
3. Python 3.12 and Node.js should already be present from local development.

Open **PowerShell** and run:

```powershell
aws --version
sam --version
py -3.12 --version
node --version
npm --version
```

If `sam build` later asks for Docker, install Docker Desktop: https://docs.docker.com/get-docker/

---

## Step 2 — Sign in to AWS

1. Open https://console.aws.amazon.com/
2. Sign in with the hackathon or IAM Identity Center user. Do **not** create root access keys.
3. In the top-right region menu, choose **Asia Pacific (Mumbai) ap-south-1**.

If you use IAM Identity Center:

```powershell
aws configure sso --profile clear-air-window
aws sso login --profile clear-air-window
$env:AWS_PROFILE = "clear-air-window"
$env:AWS_DEFAULT_REGION = "ap-south-1"
aws sts get-caller-identity
```

If the hackathon gave you temporary keys, follow those instructions instead. Do not paste secret keys into chat.

---

## Step 3 — Optional OpenAQ key (needed only for live data)

1. Open https://explore.openaq.org/
2. Create an account and copy an API key.
3. Keep the key for the SAM deploy prompt. Do not commit it.

You can deploy the first demo stack with an empty key.

To verify sources later, from the repository root:

```powershell
$env:OPENAQ_API_KEY = "paste-key-here"
.\backend\.venv\Scripts\python.exe scripts\check_sources.py
```

The script never prints the key. It writes `docs/DATA_SOURCE_CHECK.md`.

---

## Step 4 — Validate and build the backend

From the repository root `clear-air-window`:

```powershell
sam validate --lint --template-file infrastructure/template.yaml
sam build --template-file infrastructure/template.yaml
```

If the local build fails because of native packages:

```powershell
sam build --use-container --template-file infrastructure/template.yaml
```

---

## Step 5 — First backend deploy (demo, schedules off)

```powershell
sam deploy --guided --template-file .aws-sam/build/template.yaml
```

Answer the prompts as follows:

| Prompt | Value |
| --- | --- |
| Stack Name | `clear-air-window` |
| AWS Region | `ap-south-1` |
| Parameter OpenAQApiKey | leave empty for demo |
| Parameter DataMode | `demo` |
| Parameter AllowedOrigins | `http://localhost:5173` |
| Parameter EnableSchedules | `false` |
| Confirm changes before deploy | `Y` |
| Allow SAM CLI IAM role creation | `Y` |
| Disable rollback | `N` |
| Save arguments to configuration file | `Y` |
| SAM configuration file | `samconfig.toml` |
| SAM configuration environment | `default` |

If SAM warns that the Function URL is public (`AuthType: NONE`), that is expected for this bounded hackathon prototype. Anyone with the URL can call it. Reserved concurrency is a throttle, not a hard spending cap.

Copy `infrastructure/samconfig.example.toml` only as a reference. Do not commit a real OpenAQ key into `samconfig.toml`.

---

## Step 6 — Read stack outputs

AWS console path:

1. Open **CloudFormation**
2. Click stack **clear-air-window**
3. Open the **Outputs** tab
4. Copy `ApiFunctionUrl`

CLI:

```powershell
aws cloudformation describe-stacks `
  --stack-name clear-air-window `
  --region ap-south-1 `
  --query "Stacks[0].Outputs" `
  --output table

$apiUrl = aws cloudformation describe-stacks `
  --stack-name clear-air-window `
  --region ap-south-1 `
  --query "Stacks[0].Outputs[?OutputKey=='ApiFunctionUrl'].OutputValue | [0]" `
  --output text

Invoke-RestMethod "$($apiUrl.TrimEnd('/'))/health"
```

Expected: JSON with `"status": "ok"` and `"data_mode": "demo"`.

---

## Step 7 — Confirm DynamoDB

Console:

1. Open **DynamoDB**
2. Click **Tables**
3. Open **clear-air-window-data**
4. Confirm partition key `PK`, sort key `SK`
5. Open **Additional settings** / **TTL** and confirm attribute `expires_at` is enabled

CLI:

```powershell
aws dynamodb describe-table --table-name clear-air-window-data --region ap-south-1
aws dynamodb describe-time-to-live --table-name clear-air-window-data --region ap-south-1
```

Do not run repeated unbounded scans.

---

## Step 8 — Manually invoke ingestion (optional, still demo)

Create `event.json` in the repo root:

```json
{ "job": "refresh_observations" }
```

```powershell
aws lambda invoke `
  --function-name clear-air-window-ingestion `
  --cli-binary-format raw-in-base64-out `
  --payload file://event.json `
  --region ap-south-1 `
  response.json
Get-Content response.json
```

Repeat with `{ "job": "archive_forecasts" }`.

Then evaluate:

```powershell
Set-Content -Path event.json -Value '{ "job": "evaluate_forecasts" }'
aws lambda invoke `
  --function-name clear-air-window-evaluation `
  --cli-binary-format raw-in-base64-out `
  --payload file://event.json `
  --region ap-south-1 `
  response.json
```

Logs:

1. Open **CloudWatch**
2. Click **Log groups**
3. Open `/aws/lambda/clear-air-window-api` (also ingestion and evaluation)

```powershell
aws logs tail /aws/lambda/clear-air-window-api --since 10m --region ap-south-1
```

Confirm no API keys appear in logs.

---

## Step 9 — Build the frontend against the Lambda URL

```powershell
cd frontend
$env:VITE_API_BASE_URL = $apiUrl.TrimEnd('/')
npm ci
npm run build
Compress-Archive -Path .\dist\* -DestinationPath .\clear-air-window-frontend.zip -Force
```

The ZIP must contain `index.html` at the **root**, not inside a `dist` folder.

Also set `frontend/.env.local`:

```
VITE_API_BASE_URL=<ApiFunctionUrl without trailing slash>
VITE_APP_NAME=Clear Air Window
```

---

## Step 10 — Host the frontend on Amplify (manual deploy)

1. Open https://console.aws.amazon.com/amplify/
2. Confirm the region is **ap-south-1**
3. Click **Create new app** / **Host a web app**
4. Choose **Deploy without Git** (manual deployment)
5. App name: `clear-air-window`
6. Environment / branch name: `main`
7. Drag and drop `frontend/clear-air-window-frontend.zip`
8. Click **Save and deploy**
9. Wait until status is deployed
10. Copy the Amplify HTTPS URL, for example `https://main.xxxxxxxxxx.amplifyapp.com`

SPA rewrite:

1. In the Amplify app, open **Rewrites and redirects**
2. Click **Manage redirects** / **Edit**
3. Add this rule and save:

```json
[
  {
    "source": "</^[^.]+$|\\.(?!(css|gif|ico|jpg|jpeg|js|png|txt|svg|woff|woff2|map|json|webp)$)([^.]+$)/>",
    "target": "/index.html",
    "status": "200",
    "condition": null
  }
]
```

Git-based option (only if you later connect a repo):

1. Amplify → app → **Environment variables**
2. Add `VITE_API_BASE_URL` = Lambda Function URL
3. Root `amplify.yml` is already in the repository
4. Do **not** add `OPENAQ_API_KEY` to Amplify

---

## Step 11 — Point backend CORS at the Amplify origin

The Function URL CORS origin must be the **exact** Amplify origin, no trailing slash.

```powershell
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name clear-air-window `
  --region ap-south-1 `
  --capabilities CAPABILITY_IAM `
  --parameter-overrides DataMode=demo EnableSchedules=false AllowedOrigins=https://YOUR-AMPLIFY-DOMAIN
```

Replace `https://YOUR-AMPLIFY-DOMAIN` with the real Amplify URL.

Then open the Amplify URL, confirm the planner loads, and run a recommendation.

Local `.env` after AWS exists is optional. Local still uses SQLite unless you set `STORAGE_BACKEND=dynamodb`.

---

## Step 12 — Switch to live data (only after source checks)

1. Confirm `scripts/check_sources.py` succeeded or you accept the documented gaps.
2. Redeploy:

```powershell
sam deploy `
  --template-file .aws-sam/build/template.yaml `
  --stack-name clear-air-window `
  --region ap-south-1 `
  --capabilities CAPABILITY_IAM `
  --parameter-overrides DataMode=live EnableSchedules=false AllowedOrigins=https://YOUR-AMPLIFY-DOMAIN OpenAQApiKey=YOUR_OPENAQ_KEY
```

3. Invoke ingestion once (`refresh_observations`, then `archive_forecasts`).
4. Open DynamoDB → **clear-air-window-data** → **Explore table items** and confirm new records.
5. Reload the Amplify site. The demonstration banner should disappear. Live mode must not invent observations.

Environment variables that SAM writes onto the Lambdas:

| Variable | Where | Demo value | Live value |
| --- | --- | --- | --- |
| `DATA_MODE` | Lambda configuration, set by `DataMode` | `demo` | `live` |
| `STORAGE_BACKEND` | Lambda configuration | `dynamodb` | `dynamodb` |
| `DYNAMODB_TABLE` | Lambda configuration | `clear-air-window-data` | same |
| `OPENAQ_API_KEY` | Lambda configuration from NoEcho parameter | empty | your key |
| `ALLOWED_ORIGINS` | Lambda configuration from `AllowedOrigins` | Amplify URL | Amplify URL |
| `VITE_API_BASE_URL` | Amplify / frontend build | Lambda Function URL | same |

---

## Step 13 — Enable schedules after approval

Leave this until the manual invokes work.

Preferred: redeploy with `EnableSchedules=true`.

Console alternative:

1. Open **Amazon EventBridge**
2. Click **Rules**
3. Open each of:
   - `clear-air-window-observation-refresh`
   - `clear-air-window-forecast-snapshots`
   - `clear-air-window-forecast-evaluation`
4. Click **Enable**

CLI:

```powershell
aws events enable-rule --name clear-air-window-observation-refresh --region ap-south-1
aws events enable-rule --name clear-air-window-forecast-snapshots --region ap-south-1
aws events enable-rule --name clear-air-window-forecast-evaluation --region ap-south-1
aws events describe-rule --name clear-air-window-observation-refresh --region ap-south-1
```

Live forecast evaluation will show **insufficient data** until enough real snapshots match later observations. That is expected.

---

## Step 14 — Spending alarm and cleanup

Budget (alerts are **not** a hard cap):

1. Open **Billing and Cost Management**
2. Click **Budgets**
3. Create a small monthly cost budget and an email alert

Disable schedules:

```powershell
aws events disable-rule --name clear-air-window-observation-refresh --region ap-south-1
aws events disable-rule --name clear-air-window-forecast-snapshots --region ap-south-1
aws events disable-rule --name clear-air-window-forecast-evaluation --region ap-south-1
```

Delete backend stack (this deletes DynamoDB data):

```powershell
sam delete --stack-name clear-air-window --region ap-south-1
```

Delete Amplify:

1. Amplify console → app **clear-air-window** → **App settings** → copy **App ARN / App ID**
2. Or:

```powershell
aws amplify list-apps --region ap-south-1
aws amplify delete-app --app-id YOUR_APP_ID --region ap-south-1
```

Delete only these named resources.

---

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `/health` fails | CloudWatch log group `/aws/lambda/clear-air-window-api`; Function URL exists in Lambda console |
| Browser CORS error | `AllowedOrigins` must exactly match the Amplify origin |
| Frontend calls localhost | Rebuild with `VITE_API_BASE_URL` set to the Function URL |
| Live mode 503 `OPENAQ_KEY_MISSING` | Redeploy with `OpenAQApiKey` |
| Empty reliability page in live mode | Run ingestion; evaluation stays insufficient until history exists |
| Amplify deep links 404 | Add the SPA rewrite rule |
