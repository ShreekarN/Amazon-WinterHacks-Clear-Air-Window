import { Alert, Card, CardContent, Chip, Stack, Typography } from "@mui/material";
import type { ReliabilityAssessment } from "../types";
import { formatLocal, formatPm } from "../utils/format";

export function StationReliabilityCard({ assessment }: { assessment?: ReliabilityAssessment | null }) {
  if (!assessment) {
    return (
      <Card>
        <CardContent>
          <Typography>Station reliability is unavailable.</Typography>
        </CardContent>
      </Card>
    );
  }
  return (
    <Card>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center">
          <Typography variant="h3">How trustworthy is the nearby reading?</Typography>
          <Chip
            label={
              assessment.observation_reliability === "high"
                ? "Nearby and recent"
                : assessment.observation_reliability === "medium"
                  ? "Usable, with caution"
                  : assessment.observation_reliability === "low"
                    ? "Far or old"
                    : "No usable reading"
            }
            color="primary"
            variant="outlined"
          />
        </Stack>
        <Typography sx={{ mt: 1 }}>{assessment.station_name || "No nearby station"}</Typography>
        <Typography color="text.secondary">
          Station PM2.5 {formatPm(assessment.pm25)} · {assessment.distance_km ?? "—"} km away · reading is{" "}
          {assessment.freshness_rating.toLowerCase()}
        </Typography>
        <Typography variant="caption" display="block">
          Reading time {formatLocal(assessment.measurement_timestamp)} · age{" "}
          {assessment.reading_age_minutes == null ? "—" : `${Math.round(assessment.reading_age_minutes)} min`}
        </Typography>
        {assessment.disagreement_warning && (
          <Alert severity="warning" sx={{ mt: 1.5 }}>
            Nearby recent stations disagree substantially.
          </Alert>
        )}
        {assessment.spatial_resolution_warning && (
          <Alert severity="info" sx={{ mt: 1.5 }}>
            Regional forecasts cannot resolve individual ground-level differences.
          </Alert>
        )}
        <Stack spacing={0.5} sx={{ mt: 1.5 }}>
          {assessment.reasons.map((reason) => (
            <Typography key={reason} variant="body2" color="text.secondary">
              {reason}
            </Typography>
          ))}
        </Stack>
      </CardContent>
    </Card>
  );
}
