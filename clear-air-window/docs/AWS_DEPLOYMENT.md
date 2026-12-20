# AWS deployment

The detailed click-by-click procedure is in `docs/AWS_SETUP_GUIDE.md`. This file records the exact names, parameters, commands and expected outputs.

**Do not deploy until you choose to.** Local verification is already complete. This repository was not deployed to AWS during implementation.

## Region and names

- Region: `ap-south-1`
- Stack: `clear-air-window`
- Table: `clear-air-window-data`
- Lambdas: `clear-air-window-api`, `clear-air-window-ingestion`, `clear-air-window-evaluation`
- EventBridge: `clear-air-window-observation-refresh`, `clear-air-window-forecast-snapshots`, `clear-air-window-forecast-evaluation`
- Amplify app / branch: `clear-air-window` / `main`
- Template: `infrastructure/template.yaml`

## Parameters

| Parameter | First deploy |
| --- | --- |
| `OpenAQApiKey` | empty for demo |
| `DataMode` | `demo` |
| `AllowedOrigins` | `http://localhost:5173`, later the Amplify HTTPS origin |
| `EnableSchedules` | `false` |

## Commands

```powershell
aws sts get-caller-identity
sam validate --lint --template-file infrastructure/template.yaml
sam build --template-file infrastructure/template.yaml
sam deploy --guided --template-file .aws-sam/build/template.yaml
```

Expected first-deploy settings are listed in the setup guide. After deploy:

```powershell
aws cloudformation describe-stacks --stack-name clear-air-window --region ap-south-1 --query "Stacks[0].Outputs" --output table
```

Copy `ApiFunctionUrl`, then:

```powershell
Invoke-RestMethod "$($apiUrl.TrimEnd('/'))/health"
```

Expected: `"status": "ok"` and `"data_mode": "demo"`.

Build the frontend with `VITE_API_BASE_URL` set to that URL. Host `frontend/dist` on Amplify as `clear-air-window`. Add the SPA rewrite from the setup guide.

## Live data later

Redeploy with `DataMode=live` and `OpenAQApiKey`. Enable schedules only after you verify sources:

```powershell
aws events enable-rule --name clear-air-window-observation-refresh --region ap-south-1
aws events enable-rule --name clear-air-window-forecast-snapshots --region ap-south-1
aws events enable-rule --name clear-air-window-forecast-evaluation --region ap-south-1
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `/health` fails | CloudWatch `/aws/lambda/clear-air-window-api` |
| Browser CORS error | `AllowedOrigins` must match the frontend origin exactly |
| Frontend still calls localhost | Rebuild with `VITE_API_BASE_URL` |
| Live mode 503 | Redeploy with `OpenAQApiKey` |
| Evaluation insufficient | Expected until matched snapshots exist |
| Amplify deep links 404 | SPA rewrite |

A public Function URL is unauthenticated. CORS is not a security boundary. Reserved concurrency is a throttle, not a spending cap.

Local `sam validate` was **not** executed because AWS SAM CLI was not installed on the development machine.
