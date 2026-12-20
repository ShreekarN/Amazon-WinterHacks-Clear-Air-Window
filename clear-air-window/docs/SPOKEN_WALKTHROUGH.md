# Document 2 — Three-minute spoken walkthrough

Read this aloud. About 430 words. Total time: 3:00.

---

**0:00–0:25 — The problem**

Hello. This is Clear Air Window. During winter smog, people still need to run, walk, or play cricket, but the usual air-quality apps mostly show a current number and a forecast. That is not enough. Pollution can dip for an hour and spike again. A nearby station can be fresh, or it can be far away and stale. And a regional forecast often cannot tell two grounds apart. We built a planner that recommends a relatively lower-pollution window and then explains how strong the evidence is.

**0:25–0:50 — Open the app**

I am opening the local app. You can see the demonstration-data banner at the top. That means we are using labelled fixtures, not live station feeds. Across the top are five pages: Activity planner, Recovery, History, Reliability, and Methodology. I will start on the planner.

**0:50–1:25 — Live demo, cricket comparison**

I will choose cricket practice, a two-hour duration, and a comparison threshold of sixty micrograms per cubic metre. That threshold is an analytical cutoff, not a medical safety limit. I add Yamuna Practice Ground and Dwarka Outer Ground. Then I click Recommend a window. The card shows the best continuous two-hour slot, the forecast average and peak, and the station reliability. On the comparison table, one ground has a nearer, fresher reading. The other is distant and stale. We still show the actual distance and reading age. We do not pretend the fresher reading proves the air will stay cleaner later.

**1:25–1:50 — Ties, recovery, history**

If I also add CP Event Lawn, the app can report a tie, because the regional forecast grid is coarse and neighbouring venues may share the same model values. On Recovery, you can see a temporary improvement followed by another rise, and a later sustained improvement candidate. On History, the hourly chart and weekly heatmap come from past observations, not from the forecast.

**1:50–2:15 — Reliability**

On the Reliability page, forecast evaluation compares earlier predictions with later station measurements. We show MAE, RMSE, bias, and sample count. We do not invent a single accuracy percentage. If there is not enough matched history, the page says so.

**2:15–2:45 — AWS architecture, plain language**

On AWS, the React site is hosted on Amplify. The browser calls a Lambda Function URL. That Lambda runs the FastAPI recommendation engine and reads DynamoDB. Two other Lambdas do the background work. EventBridge wakes them on a schedule: refresh observations, store forecast snapshots, and later score those forecasts. We keep observations, forecasts, and evaluation results separate. Schedules stay off until we choose to enable them.

**2:45–3:00 — Close**

Clear Air Window does not promise safe air. It helps you pick a relatively better window, see whether an improvement may last, and understand when the evidence is thin. Thank you.
