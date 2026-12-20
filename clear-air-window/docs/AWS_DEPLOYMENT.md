# AWS deployment

The detailed first-time procedure is in `docs/AWS_SETUP_GUIDE.md`. This file records the names, current live parameters and verification commands.

The stack is deployed in `ap-south-1`. Live mode and scheduled EventBridge rules are enabled. Secrets stay in SAM parameters and local ignored files; they are not stored in this repository.

## Region and names

- Region: `ap-south-1`
- Stack: `clear-air-window`
- Table: `clear-air-window-data`
- Lambdas: `clear-air-window-api`, `clear-air-window-ingestion`, `clear-air-window-evaluation`
- API timeout: 90 seconds
- EventBridge: `clear-air-window-observation-refresh`, `clear-air-window-forecast-snapshots`, `clear-air-window-forecast-evaluation`
- Amplify app / branch: `clear-air-window` / `main`
- Frontend: https://main.d1anw8g8n7whsm.amplifyapp.com/
- API: https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws/
- Template: `infrastructure/template.yaml`

## Current live parameters

| Parameter | Live value |
| --- | --- |
| `OpenAQApiKey` | supplied at deploy time from a local ignored file; never committed |
| `DataMode` | `live` |
| `AllowedOrigins` | `https://main.d1anw8g8n7whsm.amplifyapp.com` |
| `EnableSchedules` | `true` |

## Commands

```powershell
aws sts get-caller-identity
sam validate --lint --template-file infrastructure/template.yaml
sam build --template-file infrastructure/template.yaml
sam deploy --template-file .aws-sam/build/template.yaml --stack-name clear-air-window --region ap-south-1 --capabilities CAPABILITY_IAM --resolve-s3 --parameter-overrides "DataMode=live EnableSchedules=true AllowedOrigins=https://main.d1anw8g8n7whsm.amplifyapp.com OpenAQApiKey=YOUR_OPENAQ_KEY"
```

After deploy:

```powershell
aws cloudformation describe-stacks --stack-name clear-air-window --region ap-south-1 --query "Stacks[0].Outputs" --output table
Invoke-RestMethod "https://tx43ndts6grnwoe74apxui3u2i0qleiv.lambda-url.ap-south-1.on.aws/health"
```

Expected: `"status": "ok"` and `"data_mode": "live"`.

Build the frontend with `VITE_API_BASE_URL` set to the Function URL. Zip `frontend/dist` with POSIX paths, then upload it to Amplify `main`.

## Caching and cost controls

- Latest station readings are reused for 15 minutes unless a scheduled ingestion job refreshes them.
- Station discovery is reused for 60 minutes.
- History fetches are reused for up to 180 minutes when cached hours exist.
- Forecast evaluation summaries are reused for 60 minutes; the scheduled evaluation job recomputes them.
- Forecast snapshots remain insert-only, so later retrievals cannot rewrite an archived prediction.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `/health` fails | CloudWatch `/aws/lambda/clear-air-window-api` |
| Browser CORS error | `AllowedOrigins` must match the frontend origin exactly |
| Frontend still calls localhost | Rebuild with `VITE_API_BASE_URL` |
| Live mode 503 | Redeploy with `OpenAQApiKey` |
| Multi-location recommendation 502 | CloudWatch duration; API timeout is 90 seconds and repeated requests should reuse cache |
| Evaluation insufficient | Expected until unique matched observation hours and distinct dates are available |
| Amplify deep links 404 | SPA rewrite |

A public Function URL is unauthenticated. CORS is not a security boundary. Reserved concurrency is a throttle, not a spending cap.
