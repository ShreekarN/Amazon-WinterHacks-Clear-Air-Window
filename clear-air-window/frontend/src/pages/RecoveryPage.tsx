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
import { CustomLegend } from "../components/charts/ChartBits";
import { CHART_MARGIN, axisTitle } from "../components/charts/chartUtils";
import { PollutionThresholdSelector } from "../components/planner/Controls";
import { usePresets } from "../hooks/useAppConfig";
import type { RecoveryPeriod, RecoveryResult } from "../types";
import { comparisonMeta } from "../utils/airQuality";
import { formatLocal, formatPm } from "../utils/format";
import { allPlaces, DEFAULT_PLACE_ID, resolvePlace } from "../utils/places";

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
  const grounds = allPlaces(presets.data);
  const [locationId, setLocationId] = useState(DEFAULT_PLACE_ID);
  const [comparisonMode, setComparisonMode] = useState("automatic");
  const selectedThreshold = comparisonMeta(comparisonMode).threshold;
  const [hours, setHours] = useState(12);
  const location = resolvePlace(grounds, locationId);

  const query = useQuery({
    queryKey: ["recovery", location?.latitude, location?.longitude, comparisonMode, selectedThreshold, hours],
    enabled: Boolean(location),
    queryFn: () =>
      apiGet<RecoveryResult>("/api/v1/recovery", {
        latitude: location!.latitude,
        longitude: location!.longitude,
        comparison_mode: comparisonMode,
        ...(selectedThreshold != null ? { threshold_pm25: selectedThreshold } : {}),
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
      <Stack spacing={1.5}>
        <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
          <FormControl size="small" sx={{ minWidth: 240 }}>
            <InputLabel>Location</InputLabel>
            <Select label="Location" value={location?.id || ""} onChange={(e) => setLocationId(e.target.value)}>
              {(grounds.length ? grounds : [location]).map((row) => (
                <MenuItem key={row.id} value={row.id}>
                  {row.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 220 }}>
            <InputLabel>How long should cleaner air last?</InputLabel>
            <Select
              label="How long should cleaner air last?"
              value={hours}
              onChange={(e) => setHours(Number(e.target.value))}
            >
              {[6, 12, 24].map((value) => (
                <MenuItem key={value} value={value}>
                  {value} hours
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Stack>
        <PollutionThresholdSelector mode={comparisonMode} onMode={setComparisonMode} />
      </Stack>
      {query.isLoading && <Skeleton height={200} />}
      {query.isError && <Alert severity="error">{(query.error as Error).message}</Alert>}
      {data && (
        <>
          <Card>
            <CardContent>
              <Typography variant="h3">Recovery summary</Typography>
              <Typography sx={{ mt: 1 }}>{data.summary}</Typography>
              {data.comparison_target_note && (
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  {data.comparison_target_note}
                </Typography>
              )}
              <Typography color="text.secondary">Current modelled PM2.5: {formatPm(data.current_pm25)}</Typography>
              <Typography color="text.secondary">
                {comparisonMode === "automatic" ? "Automatic comparison level" : "Comparison target used"}:{" "}
                {formatPm(data.threshold_pm25)}
              </Typography>
              {(data.unknown_periods || []).length > 0 && (
                <Alert severity="warning" sx={{ mt: 1 }}>
                  Some forecast hours are missing. Missing data is not treated as a pollution improvement.
                </Alert>
              )}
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
              <Typography variant="h3">Five-day pollution forecast</Typography>
              <CustomLegend
                items={[
                  {
                    label:
                      comparisonMode === "automatic"
                        ? `Near lowest available forecast ${data.threshold_pm25 ?? ""} µg/m³`
                        : `Comparison target ${data.threshold_pm25 ?? selectedThreshold} µg/m³`,
                    color: "#B45309",
                    kind: "dashed",
                  },
                  ...(data.temporary_windows[0] ? [{ label: "Temporary improvement", color: "#FDE68A", kind: "area" as const }] : []),
                  ...(data.first_sustained ? [{ label: "Sustained improvement", color: "#99F6E4", kind: "area" as const }] : []),
                  ...((data.unknown_periods || []).length
                    ? [{ label: "Missing forecast data", color: "#CBD5E1", kind: "area" as const }]
                    : []),
                ]}
              />
              <ResponsiveContainer width="100%" height={380}>
                <LineChart data={chart} margin={CHART_MARGIN}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="time" interval="preserveStartEnd" minTickGap={28} tick={{ fontSize: 11 }} label={axisTitle("Date and time (IST)", "x")} />
                  <YAxis width={92} tick={{ fontSize: 11 }} label={axisTitle("PM2.5 (µg/m³)", "y")} />
                  <Tooltip formatter={(value) => (value == null ? ["Missing", "Forecast PM2.5"] : [`${value} µg/m³`, "Forecast PM2.5"])} />
                  <Legend verticalAlign="top" height={28} />
                  {data.threshold_pm25 != null && (
                    <ReferenceLine
                      y={data.threshold_pm25}
                      stroke="#B45309"
                      strokeDasharray="4 4"
                      label={
                        comparisonMode === "automatic"
                          ? `Near lowest ${data.threshold_pm25}`
                          : `Target ${data.threshold_pm25}`
                      }
                    />
                  )}
                  {(data.unknown_periods || []).map((period) => (
                    <ReferenceArea
                      key={`missing-${period.start}`}
                      x1={formatLocal(period.start)}
                      x2={formatLocal(period.end || period.start)}
                      fill="#CBD5E1"
                      fillOpacity={0.55}
                    />
                  ))}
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
                  <Line type="monotone" dataKey="pm25" name="Regional forecast" stroke="#0F766E" dot={false} connectNulls={false} />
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
