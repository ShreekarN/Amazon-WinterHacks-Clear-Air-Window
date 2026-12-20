import { Alert, AlertTitle } from "@mui/material";
import ScienceOutlinedIcon from "@mui/icons-material/ScienceOutlined";

export function DemoBanner({ mode }: { mode?: string }) {
  if (mode !== "demo") return null;
  return (
    <Alert
      icon={<ScienceOutlinedIcon />}
      severity="warning"
      sx={{ mb: 2, border: "1px solid #F59E0B", bgcolor: "#FFFBEB" }}
    >
      <AlertTitle>Demonstration data</AlertTitle>
      This session uses deterministic synthetic observations, forecasts and evaluation fixtures. Values are labelled
      demonstration data and must not be treated as live station measurements.
    </Alert>
  );
}
