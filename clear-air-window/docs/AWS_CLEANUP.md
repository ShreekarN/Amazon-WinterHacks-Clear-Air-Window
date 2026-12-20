# AWS cleanup and spending control

Delete only the named Clear Air Window resources.

## Disable schedules first

```powershell
aws events disable-rule --name clear-air-window-observation-refresh --region ap-south-1
aws events disable-rule --name clear-air-window-forecast-snapshots --region ap-south-1
aws events disable-rule --name clear-air-window-forecast-evaluation --region ap-south-1
```

Console: EventBridge → Rules → each rule above → Disable.

## Budget alert

1. Open Billing and Cost Management
2. Open Budgets
3. Create a small monthly cost budget with an email alert

AWS Budgets documentation: https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html

Budget alerts are **not** guaranteed hard spending limits.

## Delete the backend stack

This deletes DynamoDB data in `clear-air-window-data`. Require explicit approval before running it.

```powershell
sam delete --stack-name clear-air-window --region ap-south-1
```

## Delete Amplify

```powershell
aws amplify list-apps --region ap-south-1
aws amplify delete-app --app-id YOUR_APP_ID --region ap-south-1
```

Console: Amplify → `clear-air-window` → App settings → copy App ID, then delete the app.

Nothing in this repository has been deployed, so there is currently nothing to delete.
