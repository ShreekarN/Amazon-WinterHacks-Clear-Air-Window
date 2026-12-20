import {
  Alert,
  Card,
  CardContent,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Skeleton,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api/client";
import { usePresets } from "../hooks/useAppConfig";
import type { RecoveryPeriod, RecoveryResult } from "../types";
import { formatLocal, formatPm } from "../utils/format";

function PeriodCard({ title, period, empty }: { title: string; period?: RecoveryPeriod | null; empty: string }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">{title}</Typography>
        {period ? (
          <>
            <Typography sx={{ mt: 1 }}>
              {formatLocal(period.start)} – {period.end_unknown ? "beyond forecast horizon" : formatLocal(period.end)}
            </Typography>
            <Typography color="text.secondary">
              {period.duration_hours} hours · average {formatPm(period.average_pm25)} · peak {formatPm(period.maximum_pm25)}
            </Typography>
            {period.followed_by_spike && (
              <Alert severity="warning" sx={{ mt: 1 }}>
                A later forecast increase above the threshold follows this improvement.
              </Alert>
            )}
          </>
        ) : (
          <Typography color="text.secondary" sx={{ mt: 1 }}>
            {empty}
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}

export function RecoveryPage() {
  const presets = usePresets();
  const grounds = presets.data?.demo_grounds || presets.data?.presets || [];
  const [locationId, setLocationId] = useState("demo-ground-a");
  const [threshold, setThreshold] = useState(60);
  const [hours, setHours] = useState(12);
  const location = grounds.find((row) => row.id === locationId) || grounds[0];

  const query = useQuery({
    queryKey: ["recovery", location?.latitude, location?.longitude, threshold, hours],
    enabled: Boolean(location),
    queryFn: () =>
      apiGet<RecoveryResult>("/api/v1/recovery", {
        latitude: location!.latitude,
        longitude: location!.longitude,
        threshold_pm25: threshold,
        minimum_recovery_hours: hours,
        location_id: location!.id,
      }),
    refetchInterval: 300000,
  });

  const data = query.data;
  const chart = (data?.hourly || []).map((row) => ({ time: formatLocal(row.valid_time), pm25: row.pm25, iso: row.valid_time }));

  return (
    <Stack spacing={2}>
      <Typography variant="h1">Is the improvement temporary?</Typography>
      <Typography color="text.secondary">
        Recovery analysis uses the next five days of regional PM2.5 forecasts. Sustained improvement is forecast
        language only; it does not prove that a pollution episode has ended.
      </Typography>
      <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
        <FormControl size="small" sx={{ minWidth: 240 }}>
          <InputLabel>Location</InputLabel>
          <Select label="Location" value={location?.id || ""} onChange={(e) => setLocationId(e.target.value)}>
            {grounds.map((row) => (
              <MenuItem key={row.id} value={row.id}>
                {row.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>
        <TextField
          size="small"
          type="number"
          label="Threshold µg/m³"
          value={threshold}
          onChange={(e) => setThreshold(Number(e.target.value))}
        />
        <FormControl size="small" sx={{ minWidth: 180 }}>
          <InputLabel>Sustained hours</InputLabel>
          <Select label="Sustained hours" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
            {[6, 12, 24].map((value) => (
              <MenuItem key={value} value={value}>
                {value} hours
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Stack>
      {query.isLoading && <Skeleton height={200} />}
      {query.isError && <Alert severity="error">{(query.error as Error).message}</Alert>}
      {data && (
        <>
          <Card>
            <CardContent>
              <Typography variant="h3">Recovery summary</Typography>
              <Typography sx={{ mt: 1 }}>{data.summary}</Typography>
              <Typography color="text.secondary">Current modelled PM2.5: {formatPm(data.current_pm25)}</Typography>
            </CardContent>
          </Card>
          <Grid container spacing={2}>
            <Grid item xs={12} md={4}>
              <PeriodCard
                title="Temporary improvement"
                period={data.temporary_windows[0]}
                empty="No temporary improvement window is currently identified."
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <PeriodCard
                title="Sustained improvement"
                period={data.first_sustained}
                empty="No sustained improvement candidate meets the selected duration."
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <PeriodCard
                title="Upcoming spike"
                period={data.upcoming_spikes[0]}
                empty="No elevated period is currently identified."
              />
            </Grid>
          </Grid>
          <Card>
            <CardContent>
              <Typography variant="h3">Multi-day forecast</Typography>
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="time" hide />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <ReferenceLine y={threshold} stroke="#B45309" label="Threshold" />
                  {data.temporary_windows[0] && (
                    <ReferenceArea
                      x1={formatLocal(data.temporary_windows[0].start)}
                      x2={formatLocal(data.temporary_windows[0].end || data.temporary_windows[0].start)}
                      fill="#FDE68A"
                      fillOpacity={0.4}
                    />
                  )}
                  {data.first_sustained && (
                    <ReferenceArea
                      x1={formatLocal(data.first_sustained.start)}
                      x2={formatLocal(data.first_sustained.end || data.hourly.at(-1)?.valid_time || data.first_sustained.start)}
                      fill="#99F6E4"
                      fillOpacity={0.35}
                    />
                  )}
                  <Line type="monotone" dataKey="pm25" name="Forecast PM2.5 µg/m³" stroke="#0F766E" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
          <Card>
            <CardContent>
              <Typography variant="h3">Timeline</Typography>
              <Stack spacing={1} sx={{ mt: 1 }}>
                {[...data.temporary_windows, ...data.sustained_windows].map((period) => (
                  <Typography key={period.start + period.kind}>
                    {period.kind.replaceAll("_", " ")} · {formatLocal(period.start)} · {period.duration_hours} h
                  </Typography>
                ))}
              </Stack>
            </CardContent>
          </Card>
        </>
      )}
    </Stack>
  );
}
