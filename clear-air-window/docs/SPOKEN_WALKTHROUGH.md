# Three-minute spoken walkthrough

Read this aloud. About 430 words. Total time: 3:00.

Use the live site: https://main.d1anw8g8n7whsm.amplifyapp.com/

---

**0:00–0:25 — The problem**

Hello. This is Clear Air Window. During winter smog, people still need to run, walk, or play cricket, but the usual air-quality apps mostly show a current number and a forecast. That is not enough. Pollution can dip for an hour and spike again. A nearby station can be fresh, or it can be far away and stale. Nearby stations can also disagree. And a regional forecast often cannot tell two places apart. We built a planner that recommends a relatively lower-pollution window and then explains how strong the evidence is.

**0:25–0:50 — Open the app**

I am opening the live app. Across the top are five pages: Activity planner, Recovery, History, Reliability, and Methodology. I will start on the planner. I do not need to type a PM2.5 number. I can ask for the lowest available pollution, or choose a comparison target. India’s CPCB bands are 24-hour categories, not hourly safety limits.

**0:50–1:25 — Activity comparison**

I will choose cricket practice. The duration becomes two hours, and the result looks for an uninterrupted sports-ground session. Running compares venues and real pedestrian route distance. Walking keeps flexible start times. An outdoor event uses the selected duration and flags forecast increases. I add India Gate and Lodhi Garden. The map jumps to the latest place. Then I click Recommend a window. The recommended place is the large heading, with the time, forecast average, peak and evidence reliability underneath. If nearby stations disagree, I can see each station’s reading, distance, time, age and freshness. An outdoor event flags hour-to-hour forecast increases and can suggest a later lower window.

**1:25–1:50 — Recovery and history**

On Recovery, you can see whether a cleaner period is a temporary dip or a longer stretch. Changing the comparison target changes the result. On History, the hourly chart labels the hour and PM2.5. The heatmap colours follow the displayed numbers, including values above 160. Grey squares mean no reading yet, not clean air.

**1:50–2:15 — Reliability**

On the Reliability page, earlier forecasts are compared with later station measurements using unique matched hours. The error chart shows whether the forecast was too high or too low. A local adjustment is kept only if it helped on later unseen hours. We do not retrain the global model, and we do not invent a single accuracy percentage.

**2:15–2:45 — AWS architecture, plain language**

On AWS, the React site is hosted on Amplify. The browser calls a Lambda Function URL. That Lambda runs the recommendation engine and reads DynamoDB. Other Lambdas refresh observations, store forecast snapshots, and later score those forecasts. EventBridge wakes them on a schedule. We keep observations, forecasts, and evaluation results separate.

**2:45–3:00 — Close**

Clear Air Window does not promise safe air. It helps you pick a relatively better window, see whether an improvement may last, and understand when the evidence is thin. Thank you.
