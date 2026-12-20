import {
  Alert,
  Card,
  CardContent,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import type { RecommendationResponse } from "../../types";
import { formatLocal, formatPm } from "../../utils/format";

export function ActivityWorkflow({ data }: { data: RecommendationResponse }) {
  const plan = data.activity_plan;
  const activity = data.activity_type || "other";
  if (!plan) return null;
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">
          {activity === "running"
            ? "Running route and venue comparison"
            : activity === "walking"
              ? "Walking route and flexible starts"
              : activity === "cricket"
                ? "Uninterrupted cricket practice"
                : activity === "event"
                  ? "Outdoor event period"
                  : "Activity plan"}
        </Typography>
        <Stack spacing={1} sx={{ mt: 1 }}>
          {(plan.notes || []).map((note) => (
            <Typography key={note} variant="body2" color="text.secondary">
              {note}
            </Typography>
          ))}
        </Stack>
        {(activity === "running" || activity === "walking") && (
          <Stack spacing={1} sx={{ mt: 1.5 }}>
            {(plan.routes || []).length === 0 && (
              <Typography variant="body2">A pedestrian route needs at least one destination place or suggested venue.</Typography>
            )}
            {(plan.routes || []).map((route) => (
              <Alert key={`${route.origin_name}-${route.destination_name}`} severity={route.status === "ok" ? "info" : "warning"}>
                {route.origin_name} → {route.destination_name}:{" "}
                {route.status === "ok"
                  ? `${((route.distance_m || 0) / 1000).toFixed(2)} km · ${Math.round((route.duration_s || 0) / 60)} min`
                  : route.message || "Route unavailable"}
                {activity === "running" && route.distance_gap_km != null
                  ? ` · ${route.distance_gap_km} km from the preferred running distance`
                  : ""}
                . {route.label || route.pollution_note}
              </Alert>
            ))}
            {(activity === "running" || activity === "walking") && (
              <TableContainer sx={{ overflowX: "auto" }}>
                <Table size="small" sx={{ minWidth: 520 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>{activity === "walking" ? "Walking place" : "Running venue"}</TableCell>
                      <TableCell>Best forecast average</TableCell>
                      <TableCell>{activity === "walking" ? "Walk peak" : "Session peak"}</TableCell>
                      <TableCell>Pedestrian route</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(data.comparison || []).map((row) => {
                      const peak = (plan.session_peaks || []).find((item) => item.location_name === row.name);
                      const venueRoute = (plan.venue_routes || []).find((item) => item.destination_name === row.name);
                      const pathRoute = (plan.routes || []).find((item) => item.destination_name === row.name);
                      const routeKm =
                        venueRoute?.distance_km ??
                        (pathRoute?.distance_m == null ? null : Number((pathRoute.distance_m / 1000).toFixed(2)));
                      const isStart =
                        row.name === data.recommended_location?.name ||
                        (!data.recommended_location && row.name === (plan.routes || [])[0]?.origin_name);
                      return (
                        <TableRow key={String(row.location_id)}>
                          <TableCell>{String(row.name)}</TableCell>
                          <TableCell>{formatPm(row.best_average_pm25 as number)}</TableCell>
                          <TableCell>{formatPm(peak?.peak_pm25)}</TableCell>
                          <TableCell>
                            {routeKm != null
                              ? `${routeKm} km`
                              : isStart
                                ? "Start venue"
                                : "—"}
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
            {(plan.session_peaks || []).map((peak) => (
              <Typography key={`${peak.location_name}-${peak.peak_time}`} variant="body2">
                {peak.location_name}: forecast peak {formatPm(peak.peak_pm25)} at {formatLocal(peak.peak_time)}
              </Typography>
            ))}
          </Stack>
        )}
        {activity === "walking" && (
          <Stack spacing={0.5} sx={{ mt: 1.5 }}>
            <Typography variant="subtitle2">Flexible walking starts</Typography>
            {(plan.alternative_start_times || []).slice(0, 6).map((row) => (
              <Typography key={`${row.location_name}-${row.start}`} variant="body2">
                {row.location_name}: {formatLocal(row.start)} – {formatLocal(row.end)} · {formatPm(row.average_pm25)}
              </Typography>
            ))}
          </Stack>
        )}
        {activity === "cricket" && (
          <Stack spacing={0.5} sx={{ mt: 1.5 }}>
            <Typography variant="subtitle2">Sports-ground comparison</Typography>
            <TableContainer sx={{ overflowX: "auto" }}>
            <Table size="small" sx={{ minWidth: 560 }}>
              <TableHead>
                <TableRow>
                  <TableCell>Ground</TableCell>
                  <TableCell>Best forecast average</TableCell>
                  <TableCell>Uninterrupted session</TableCell>
                  <TableCell>Forecast rise</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {(plan.uninterrupted_sessions || []).map((row) => (
                  <TableRow key={`${row.location_name}-${row.start}`}>
                    <TableCell>{row.location_name}</TableCell>
                    <TableCell>{formatPm(row.average_pm25)}</TableCell>
                    <TableCell>
                      {formatLocal(row.start)} – {formatLocal(row.end)}
                    </TableCell>
                    <TableCell>
                      {row.forecast_rise_ug_m3 == null
                        ? "—"
                        : `${row.forecast_rise_ug_m3} µg/m³${row.rise_during_session ? " · rise flagged" : ""}`}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            </TableContainer>
            {(plan.session_peaks || []).map((peak) => (
              <Typography key={`peak-${peak.location_name}`} variant="body2">
                Forecast peak during practice at {peak.location_name}: {formatPm(peak.peak_pm25)} at {formatLocal(peak.peak_time)}
              </Typography>
            ))}
          </Stack>
        )}
        {activity === "event" && (
          <Stack spacing={0.5} sx={{ mt: 1.5 }}>
            <Typography variant="subtitle2">Event duration and forecast increases</Typography>
            <Typography variant="body2">
              Planned event length: {data.duration_hours || plan.duration_hours || "—"} hours.
            </Typography>
            {(plan.event_spikes || []).length === 0 && (
              <Typography variant="body2">No significant forecast increase is currently flagged for the event horizon.</Typography>
            )}
            {(plan.event_spikes || []).map((spike) => (
              <Typography key={`${spike.location_name}-${spike.start}`} variant="body2">
                {spike.location_name}: forecast increase at {formatLocal(spike.start)}
                {spike.from_pm25 != null && spike.to_pm25 != null
                  ? ` from ${formatPm(spike.from_pm25)} to ${formatPm(spike.to_pm25)}`
                  : ` · peak ${formatPm(spike.maximum_pm25)}`}
                {spike.increase_ug_m3 != null ? ` · rise ${spike.increase_ug_m3} µg/m³` : ""}
              </Typography>
            ))}
            {data.postponement?.suggested && (
              <Alert severity="info">
                {data.postponement.reason}
                {typeof data.postponement.period?.start === "string"
                  ? ` Later period: ${formatLocal(String(data.postponement.period.start))}${
                      typeof data.postponement.period.end === "string"
                        ? ` – ${formatLocal(String(data.postponement.period.end))}`
                        : ""
                    }.`
                  : ""}
                {data.postponement.outside_selected_range
                  ? " This later period is outside the originally selected time range."
                  : ""}
              </Alert>
            )}
          </Stack>
        )}
        {plan.shorter_duration_alternative && activity !== "event" && (
          <Typography variant="body2" sx={{ mt: 1.5 }}>
            Shorter alternative: {plan.shorter_duration_alternative.location_name} for{" "}
            {plan.shorter_duration_alternative.duration_hours} hour(s), forecast average{" "}
            {formatPm(plan.shorter_duration_alternative.average_pm25)}.
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}
