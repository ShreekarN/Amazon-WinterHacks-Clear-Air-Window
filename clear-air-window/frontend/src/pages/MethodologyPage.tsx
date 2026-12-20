import { Accordion, AccordionDetails, AccordionSummary, Card, CardContent, Stack, Typography } from "@mui/material";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";

const SECTIONS = [
  {
    title: "Data sources",
    body: "OpenAQ supplies nearby station readings, coordinates and timestamps. Open-Meteo supplies CAMS regional PM2.5 and PM10 forecasts. OpenStreetMap supplies the map.",
  },
  {
    title: "Observations versus forecasts",
    body: "A station measurement is a local observation at a documented time. A forecast is a regional model estimate for a future hour. The application never converts one into the other.",
  },
  {
    title: "Station reliability heuristics",
    body: "High reliability requires a valid PM2.5 reading within 2 km and 60 minutes. Medium allows 5 km and 180 minutes. These are hackathon heuristics, not calibrated representativeness probabilities. Distance and reading age are always shown. Nearby recent stations are compared only when they are within 5 km, no older than 180 minutes, and measured within 90 minutes of each other. A large disagreement means the exact local condition remains uncertain, even if the selected station is nearby and recent.",
  },
  {
    title: "Activity workflows",
    body: "Running compares venues, forecast peaks and real pedestrian route distance. Walking keeps flexible start times and pedestrian routes. Cricket looks for an uninterrupted sports-ground session. Outdoor events use the selected duration, flag forecast increases and can suggest postponement. Routes are geographical. Regional CAMS forecasts are not street-level pollution.",
  },
  {
    title: "Historical statistics",
    body: "Hourly medians, means and percentiles use actual observations in local time. The median is the middle historical value. The shaded band is the middle half of past readings. Heatmap squares with little history are shown faintly and labelled as limited, rather than left blank.",
  },
  {
    title: "Forecast verification",
    body: "Previously stored forecasts are matched to later station observations. Overall sufficiency uses unique matched observation hours and distinct dates, not the count of lead-time pairs. MAE is the average miss, RMSE gives extra weight to large misses, and mean bias shows whether forecasts tend to run high or low. A local calibration is used only if a chronological held-out check improves those metrics. A calibrated estimate is never labelled as a station observation.",
  },
  {
    title: "Spatial resolution",
    body: "CAMS global forecasts for India are coarse, about 45 km. Nearby grounds can receive identical forecasts. The application reports ties instead of inventing ground-level differences.",
  },
  {
    title: "If a reading is missing",
    body: "If a live station reading or forecast is missing, the app says so. It does not invent a cleaner number to fill the gap.",
  },
  {
    title: "Health and interpretation",
    body: "Automatic comparison finds the lowest available window without requiring a PM2.5 number. CPCB PM2.5 bands for India are 24-hour concentration categories: Good 0–30, Satisfactory 31–60, Moderate 61–90, Poor 91–120, Very Poor 121–250, Severe above 250 µg/m³. They are not official hourly AQI categories, not the overall AQI, and not a personal safety limit. Relatively lower pollution is not a guarantee of safe outdoor conditions.",
  },
];

export function MethodologyPage() {
  return (
    <Stack spacing={2}>
      <Typography variant="h1">Data and methodology</Typography>
      <Typography color="text.secondary">
        Clear Air Window is a decision-support prototype. It explains evidence and limitations rather than issuing a
        single unexplained score.
      </Typography>
      {SECTIONS.map((section) => (
        <Accordion key={section.title} defaultExpanded={section.title === "Data sources"}>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography fontWeight={700}>{section.title}</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography>{section.body}</Typography>
          </AccordionDetails>
        </Accordion>
      ))}
      <Card>
        <CardContent>
          <Typography variant="h3">Attribution</Typography>
          <Typography sx={{ mt: 1 }}>
            When live data is used: OpenAQ; Open-Meteo and Copernicus Atmosphere Monitoring Service (CAMS); ©
            OpenStreetMap contributors.
          </Typography>
        </CardContent>
      </Card>
    </Stack>
  );
}
