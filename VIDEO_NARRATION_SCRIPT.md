# Clear Air Window — under 3 minute video narration

**App to show:** https://main.d1anw8g8n7whsm.amplifyapp.com/  
**Target length:** about 2 minutes 30 seconds (stay under 3:00)  
**Tip:** hard-refresh once, then start recording. Speak calmly. Click while you talk.

---

## Full script (say this)

### [0:00–0:25] Open the home page — Activity planner

“Hi — this is Clear Air Window. During winter smog, people need to know when and where outdoor activity is relatively better — but one AQI number is not enough. The hard part is unreliable data: a nearby fresh station versus a distant reading from hours ago, and nearby stations that sometimes disagree.”

### [0:25–1:15] Run a recommendation

*(Leave Lowest available pollution on. Click Running, show duration becomes 1 hour and preferred distance. Switch to Walking, then Outdoor event, then Cricket practice. Add India Gate, then Lodhi Garden. Click Recommend.)*

“I don’t need to type a PM2.5 number. I can ask for the lowest available pollution, or choose a comparison target based on India’s 24-hour categories. Those categories are not hourly safety limits.

Each activity has its own workflow. Running compares venues and real pedestrian route distance. Walking keeps flexible start times. Cricket looks for an uninterrupted practice session. An outdoor event uses the selected duration and flags forecast increases. The routes are geographical. The forecast is regional, not street-level pollution.

The recommended place is the large heading. Under it I see the activity, the time, the forecast average, the peak, and how reliable the evidence is.”

### [1:15–1:40] Point at reliability / comparison bits on the same page

“If nearby recent stations disagree, the app shows each station’s reading, distance, time, age and freshness, plus the size of the difference. A station can be nearby and recent while the local condition is still uncertain. If two places share the same regional forecast, the app says no single location could be reliably distinguished. The chart labels time in India and PM2.5.”

### [1:40–2:05] Open Recovery

*(Click Recovery. Optionally switch from Lowest available pollution to Satisfactory.)*

“On Recovery, I can see whether a cleaner period is just a temporary dip, or a longer stretch. Changing the comparison target changes the analysis. Missing forecast hours are not treated as cleaner air.”

### [2:05–2:25] Open History

*(Click History.)*

“History shows what pollution usually looks like by hour and weekday. The chart labels the hour and the PM2.5 level. On the heatmap, colour follows the numbers shown, including high values. Grey squares mean no reading yet, not clean air.”

### [2:25–2:45] Open Reliability (brief)

*(Click Reliability.)*

“Reliability compares earlier forecasts with later station readings, using unique matched hours. The error chart shows whether the forecast was too high or too low. A local adjustment is used only if it helped on later unseen hours. We do not retrain the global model, and we do not invent an accuracy score.”

### [2:45–2:55] Close on Methodology or back to planner

“Built on AWS with EventBridge, Lambda, DynamoDB, and Amplify. Clear Air Window helps you choose a better outdoor window — with evidence, and with clear limits. Lower pollution is not a guarantee of safe air. Thanks.”

---

## Ultra-short backup (if you are running long) — ~90 seconds

“Clear Air Window helps people pick the best time and place for outdoor activity during winter smog.

I choose cricket, running, walking or an outdoor event, pick real Delhi NCR places, and the map jumps there. I do not need to invent a PM2.5 number. The recommended place is shown clearly, with the time, forecast average and peak. If nearby stations disagree, I can see the actual readings. Running and walking can show real route distance, but the forecast is regional.

Recovery shows whether improvement is temporary or sustained. History shows typical patterns. Reliability explains when the forecast missed the station.

AWS backend, live OpenAQ and Open-Meteo data. Relatively lower pollution is not medical safety. That’s Clear Air Window.”

---

## Click checklist while speaking

1. Activity planner → Running, Walking, Outdoor event, then cricket → Lowest available pollution → India Gate + Lodhi Garden → Recommend  
2. Point at the place heading, time, chart labels, station disagreement evidence, any tie or uncertainty  
3. Recovery, including a comparison-target change  
4. History: hourly chart + heatmap  
5. Reliability: unique hours, forecast vs station, and the error chart  
6. End on planner or Methodology  

---

## Words to avoid

- “Safe air” / “healthy to go out”  
- “92% accurate”  
- “We retrained the forecast”  
- “We guarantee cleaner air”
- “Street-level cleanest route”
