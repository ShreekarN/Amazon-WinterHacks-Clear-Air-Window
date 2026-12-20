import { Alert, Box, Card, CardContent, Chip, Stack, Typography } from "@mui/material";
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
  const evidence = assessment.disagreement_evidence;
  const stations = evidence?.comparable_stations || evidence?.stations || [];
  return (
    <Card>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center">
          <Typography variant="h3">Nearby station reading</Typography>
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
          Distance and freshness, separate from station agreement: {assessment.distance_km ?? "—"} km ·{" "}
          {assessment.freshness_rating.toLowerCase()} · {formatPm(assessment.pm25)}
        </Typography>
        <Typography variant="caption" display="block">
          Reading time {formatLocal(assessment.measurement_timestamp)} · age{" "}
          {assessment.reading_age_minutes == null ? "—" : `${Math.round(assessment.reading_age_minutes)} min`}
        </Typography>
        {evidence?.selection_reason && (
          <Typography variant="body2" sx={{ mt: 1 }}>
            {evidence.selection_reason}
          </Typography>
        )}
        {evidence?.triggered && (
          <Alert severity="warning" sx={{ mt: 1.5 }}>
            Nearby recent stations disagree, so the exact local pollution condition remains uncertain. A station can still
            be nearby and recent while the surrounding measurements remain inconsistent.
          </Alert>
        )}
        {evidence?.triggered && evidence.comparable_note && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            {evidence.comparable_note}
          </Typography>
        )}
        {evidence?.triggered && (
          <Stack spacing={1} sx={{ mt: 1.5 }}>
            {stations.map((station) => (
              <Box key={station.station_id} sx={{ border: "1px solid #E2E8F0", borderRadius: 2, p: 1.25 }}>
                <Typography fontWeight={700}>{station.station_name}</Typography>
                <Typography variant="body2">
                  {station.primary ? "Primary observation source" : "Compared station"} · {formatPm(station.pm25)}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Distance {station.distance_km == null ? "—" : `${station.distance_km} km`} · time{" "}
                  {formatLocal(station.measurement_timestamp)} · age{" "}
                  {station.reading_age_minutes == null ? "—" : `${Math.round(station.reading_age_minutes)} min`} ·
                  freshness {station.freshness_rating || "—"}
                </Typography>
              </Box>
            ))}
          </Stack>
        )}
        {(evidence?.pairs || []).map((pair) => (
          <Typography key={`${pair.left_station_name}-${pair.right_station_name}`} variant="body2" sx={{ mt: 1 }}>
            {pair.left_station_name} {formatPm(pair.left_pm25)} vs {pair.right_station_name} {formatPm(pair.right_pm25)}:
            difference {pair.absolute_difference_ug_m3} µg/m³
            {pair.relative_difference != null ? ` (${Math.round(pair.relative_difference * 100)}% relative)` : ""}.
            Timestamps were {pair.timestamp_gap_minutes ?? "—"} minutes apart
            {pair.temporally_comparable ? " and treated as comparable." : "."}
          </Typography>
        ))}
        {assessment.spatial_resolution_warning && (
          <Alert severity="info" sx={{ mt: 1.5 }}>
            Regional forecasts cannot resolve individual ground-level differences.
          </Alert>
        )}
        <Stack spacing={0.5} sx={{ mt: 1.5 }}>
          {assessment.reasons
            .filter((reason) => !/disagree/i.test(reason))
            .map((reason) => (
              <Typography key={reason} variant="body2" color="text.secondary">
                {reason}
              </Typography>
            ))}
        </Stack>
      </CardContent>
    </Card>
  );
}
