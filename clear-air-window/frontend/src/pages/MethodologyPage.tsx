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
    body: "High reliability requires a valid PM2.5 reading within 2 km and 60 minutes. Medium allows 5 km and 180 minutes. These are hackathon heuristics, not calibrated representativeness probabilities. Distance and reading age are always shown.",
  },
  {
    title: "Historical statistics",
    body: "Hourly medians, means and percentiles use actual observations in local time. The median is the middle historical value. The shaded band is the middle half of past readings. Heatmap squares with little history are shown faintly and labelled as limited, rather than left blank.",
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
    title: "If a reading is missing",
    body: "If a live station reading or forecast is missing, the app says so. It does not invent a cleaner number to fill the gap.",
  },
  {
    title: "Health and interpretation",
    body: "PM2.5 comparison buttons use India CPCB 24-hour categories for Delhi NCR: Low up to 60, Medium up to 90, High up to 120, and Very high winter smog up to 250. These are comparison levels, not an hourly medical safety limit. Relatively lower pollution is not a guarantee of safe outdoor conditions.",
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
