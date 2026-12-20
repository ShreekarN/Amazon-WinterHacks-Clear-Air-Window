import { Accordion, AccordionDetails, AccordionSummary, Card, CardContent, Stack, Typography } from "@mui/material";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";

const SECTIONS = [
  {
    title: "Data sources",
    body: "OpenAQ supplies station observations, coordinates and timestamps. Open-Meteo supplies CAMS global PM2.5 and PM10 forecasts. OpenStreetMap supplies the map. Demonstration mode uses labelled synthetic fixtures.",
  },
  {
    title: "Observations versus forecasts",
    body: "A station measurement is a local observation at a documented time. A forecast is a regional model estimate for a future hour. The application never converts one into the other.",
  },
  {
    title: "Station reliability heuristics",
    body: "High reliability requires a valid PM2.5 reading within 2 km and 60 minutes. Medium allows 5 km and 180 minutes. These are hackathon heuristics, not calibrated representativeness probabilities. Distance and reading age are always shown.",
  },
  {
    title: "Historical statistics",
    body: "Hourly medians, means and percentiles use actual observations in local time. Percentiles use linear interpolation of closest ranks. Hour-of-day buckets need at least 7 distinct days. Heatmap cells need at least 3 samples.",
  },
  {
    title: "Forecast verification",
    body: "Previously stored forecasts are matched to later station observations. MAE, RMSE, bias and underestimation frequency are reported by lead-time bucket. Results describe model-versus-station performance, not venue-level accuracy.",
  },
  {
    title: "Spatial resolution",
    body: "CAMS global forecasts for India are coarse, about 45 km. Nearby grounds can receive identical forecasts. The application reports ties instead of inventing ground-level differences.",
  },
  {
    title: "Demonstration mode",
    body: "Demo mode needs no API keys or AWS credentials. Fixtures include stale stations, missing observations, forecast ties and seven days of evaluation pairs. Live mode never silently falls back to demonstration data.",
  },
  {
    title: "Health and interpretation",
    body: "The 60 µg/m³ default is an analytical comparison threshold, not an hourly medical safety limit or official AQI category. Relatively lower pollution is not a guarantee of safe outdoor conditions.",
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
