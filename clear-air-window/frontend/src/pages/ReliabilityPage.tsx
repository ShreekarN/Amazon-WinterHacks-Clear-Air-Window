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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api/client";
import { CustomLegend } from "../components/charts/ChartBits";
import { CHART_MARGIN, axisTitle } from "../components/charts/chartUtils";
import { StationReliabilityCard } from "../components/StationReliabilityCard";
import { usePresets } from "../hooks/useAppConfig";
import type { EvaluationResult, ReliabilityAssessment, Station } from "../types";
import { formatLocal, formatPm } from "../utils/format";
import { allPlaces, DEFAULT_PLACE_ID, resolvePlace } from "../utils/places";

export function ReliabilityPage() {
  const presets = usePresets();
  const places = allPlaces(presets.data);
  const [locationId, setLocationId] = useState(DEFAULT_PLACE_ID);
  const location = resolvePlace(places, locationId);
  const query = useQuery({
    queryKey: ["reliability", location?.id],
    enabled: Boolean(location),
    queryFn: () =>
      apiGet<{
        assessment: ReliabilityAssessment;
        evaluation: EvaluationResult;
        stations: Station[];
        data_mode: string;
      }>("/api/v1/reliability", {
        latitude: location!.latitude,
        longitude: location!.longitude,
      }),
  });
  const evaluation = query.data?.evaluation;
  const [lead, setLead] = useState("all");
  const selectedBucket = (evaluation?.buckets || []).find((row) => row.lead_time_bucket === lead);
  const pairs = (
    lead === "all"
      ? evaluation?.chart_series || evaluation?.matched_pairs || []
      : selectedBucket?.matched_pairs || []
  )
    .slice()
    .sort((a, b) => a.valid_time.localeCompare(b.valid_time));
  const series = pairs.map((row) => ({
    time: formatLocal(row.valid_time),
    forecast: row.forecast,
    observation: row.observation ?? null,
    calibrated: row.calibrated ?? null,
    error: row.error,
  }));
  const showCalibrated = series.some((row) => row.calibrated != null);

  return (
    <Stack spacing={2}>
      <Typography variant="h1">How much evidence supports the forecast?</Typography>
      <Typography color="text.secondary">
        Station reliability and forecast-versus-station performance are shown separately. No combined confidence
        percentage is calculated.
      </Typography>
      <FormControl size="small" sx={{ maxWidth: 280 }}>
        <InputLabel>Location</InputLabel>
        <Select label="Location" value={location?.id || ""} onChange={(e) => setLocationId(e.target.value)}>
            {(places.length ? places : [location]).map((row) => (
              <MenuItem key={row.id} value={row.id}>
                {row.name}
              </MenuItem>
            ))}
        </Select>
      </FormControl>
      {query.isLoading && <Skeleton height={220} />}
      {query.isError && <Alert severity="error">{(query.error as Error).message}</Alert>}
      {query.data && (
        <Grid container spacing={2}>
          <Grid item xs={12} md={5}>
            <StationReliabilityCard assessment={query.data.assessment} />
          </Grid>
          <Grid item xs={12} md={7}>
            <Card>
              <CardContent>
                <Typography variant="h3">Did earlier forecasts match later station readings?</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  MAE is the average size of the miss, in the same PM2.5 units. Bias below zero means the forecast was
                  usually lower than the nearby station. These numbers describe forecast-versus-station differences.
                  They are not a personal accuracy score.
                </Typography>
                {evaluation?.labelled_demonstration && (
                  <Alert severity="warning" sx={{ mt: 1 }}>
                    These evaluation numbers come from sample data, not live station checks.
                  </Alert>
                )}
                {evaluation?.history_station_note && (
                  <Alert severity="info" sx={{ mt: 1 }}>
                    {evaluation.history_station_note}
                  </Alert>
                )}
                {evaluation?.mean_bias != null && evaluation.mean_bias < -20 && (
                  <Alert severity="warning" sx={{ mt: 1 }}>
                    Earlier forecasts were often much lower than the station later measured. That gap is real. This
                    app does not retrain the global forecast model. It shows the miss so you can treat the forecast
                    cautiously.
                  </Alert>
                )}
                {evaluation?.status !== "sufficient_data" && (
                  <Alert severity="info" sx={{ mt: 1 }}>
                    {evaluation?.message ||
                      "Forecast evaluation is collecting data. Insufficient matched historical forecasts are currently available."}
                  </Alert>
                )}
                <Typography sx={{ mt: 1 }}>
                  Matched forecast-observation pairs: {evaluation?.matched_pair_count ?? evaluation?.sample_count ?? 0}
                </Typography>
                <Typography>Unique matched observation hours: {evaluation?.unique_observation_hours ?? "—"}</Typography>
                <Typography>Distinct observation dates: {evaluation?.distinct_dates ?? "—"}</Typography>
                <Typography>
                  Evaluation period: {formatLocal(evaluation?.evaluation_period_start)} to{" "}
                  {formatLocal(evaluation?.evaluation_period_end)}
                </Typography>
                <Typography>MAE: {evaluation?.mae ?? "—"} µg/m³ — average size of the miss</Typography>
                <Typography>RMSE: {evaluation?.rmse ?? "—"} µg/m³ — gives extra weight to large misses</Typography>
                <Typography>
                  Mean bias: {evaluation?.mean_bias ?? "—"} µg/m³ — below zero means forecasts were usually lower than the
                  station
                </Typography>
                <Typography>
                  Underestimation frequency: {evaluation?.underestimation_percentage ?? "—"}
                  {evaluation?.underestimation_percentage != null ? "%" : ""} — how often the forecast was lower than the
                  station
                </Typography>
                {evaluation?.calibration && (
                  <Alert severity={evaluation.calibration.enabled ? "success" : "info"} sx={{ mt: 1 }}>
                    Calibration status: {evaluation.calibration.status}.{" "}
                    {evaluation.calibration.reason ||
                      "A calibrated estimate is shown only if it improved held-out hours. It is never labelled as a station observation."}
                  </Alert>
                )}
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <Alert severity="info">
              CAMS global forecasts used for India have coarse geographical resolution, about 45 km. Nearby grounds may
              share identical model values.
            </Alert>
          </Grid>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Nearby stations</Typography>
                <TableContainer sx={{ overflowX: "auto" }}>
                  <Table size="small" sx={{ minWidth: 560 }}>
                    <TableHead>
                      <TableRow>
                        <TableCell>Station</TableCell>
                        <TableCell>Distance</TableCell>
                        <TableCell>Latest PM2.5</TableCell>
                        <TableCell>Timestamp</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {query.data.stations.map((station) => (
                        <TableRow key={station.station_id}>
                          <TableCell>{station.display_name || station.name}</TableCell>
                          <TableCell>{station.distance_km} km</TableCell>
                          <TableCell>{formatPm(station.latest_pm25)}</TableCell>
                          <TableCell>{formatLocal(station.measurement_timestamp)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12}>
            <FormControl size="small" sx={{ minWidth: 220 }}>
              <InputLabel>Forecast lead time</InputLabel>
              <Select label="Forecast lead time" value={lead} onChange={(e) => setLead(e.target.value)}>
                <MenuItem value="all">One forecast per hour, shortest lead</MenuItem>
                {["1-6h", "6-24h", "24-48h", "48-72h"].map((bucket) => (
                  <MenuItem key={bucket} value={bucket}>
                    {bucket} ahead
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Typography variant="caption" display="block" sx={{ mt: 1 }}>
              Lead time is how far in advance the prediction was made. Charts use one forecast per observation hour and
              stay in time order.
            </Typography>
          </Grid>
          {series.length > 0 && (
            <>
              <Grid item xs={12} md={7}>
                <Card>
                  <CardContent>
                    <Typography variant="h3">Earlier forecast vs later station reading</Typography>
                    <ResponsiveContainer width="100%" height={360}>
                      <LineChart data={series} margin={CHART_MARGIN}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="time" interval="preserveStartEnd" minTickGap={28} tick={{ fontSize: 11 }} label={axisTitle("Date and time (IST)", "x")} />
                        <YAxis width={92} tick={{ fontSize: 11 }} label={axisTitle("PM2.5 (µg/m³)", "y")} />
                        <Tooltip
                          formatter={(value) => (value == null ? ["Missing", "PM2.5"] : [`${value} µg/m³`, "PM2.5"])}
                        />
                        <Legend verticalAlign="top" height={28} />
                        <Line dataKey="forecast" name="Previously issued forecasts" stroke="#2563EB" dot={false} connectNulls={false} />
                        <Line
                          dataKey="observation"
                          name="Actual station observations"
                          stroke="#0F766E"
                          dot={false}
                          connectNulls={false}
                        />
                        {showCalibrated && (
                          <Line
                            dataKey="calibrated"
                            name="Calibrated estimates"
                            stroke="#7C3AED"
                            dot={false}
                            connectNulls={false}
                          />
                        )}
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} md={5}>
                <Card>
                  <CardContent>
                    <Typography variant="h3">How far off was the forecast?</Typography>
                    <CustomLegend
                      items={[
                        { label: "Overestimation (forecast higher)", color: "#B45309", kind: "bar" },
                        { label: "Underestimation (forecast lower)", color: "#2563EB", kind: "bar" },
                        { label: "Zero error", color: "#0F172A" },
                      ]}
                    />
                    <ResponsiveContainer width="100%" height={360}>
                      <BarChart data={series} margin={CHART_MARGIN}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="time" interval="preserveStartEnd" minTickGap={28} tick={{ fontSize: 11 }} label={axisTitle("Date and time (IST)", "x")} />
                        <YAxis width={92} tick={{ fontSize: 11 }} label={axisTitle("Forecast error (µg/m³)", "y")} />
                        <Tooltip
                          formatter={(value) => {
                            const numeric = Number(value);
                            const label =
                              numeric > 0
                                ? "Overestimation (forecast higher)"
                                : numeric < 0
                                  ? "Underestimation (forecast lower)"
                                  : "Zero error";
                            return [`${value} µg/m³`, label];
                          }}
                        />
                        <ReferenceLine y={0} stroke="#0F172A" />
                        <Bar dataKey="error" name="Forecast minus station" legendType="none">
                          {series.map((row, index) => (
                            <Cell key={`${row.time}-${index}`} fill={(row.error ?? 0) >= 0 ? "#B45309" : "#2563EB"} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </Grid>
            </>
          )}
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h3">Lead-time metrics</Typography>
                <TableContainer sx={{ overflowX: "auto" }}>
                <Table size="small" sx={{ minWidth: 520 }}>
                  <TableHead>
                    <TableRow>
                      <TableCell>Bucket</TableCell>
                      <TableCell>Samples</TableCell>
                      <TableCell>MAE</TableCell>
                      <TableCell>RMSE</TableCell>
                      <TableCell>Bias</TableCell>
                      <TableCell>Status</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(evaluation?.buckets || []).map((bucket) => (
                      <TableRow key={bucket.lead_time_bucket}>
                        <TableCell>{bucket.lead_time_bucket}</TableCell>
                        <TableCell>{bucket.sample_count}</TableCell>
                        <TableCell>{bucket.mae ?? "—"}</TableCell>
                        <TableCell>{bucket.rmse ?? "—"}</TableCell>
                        <TableCell>{bucket.mean_bias ?? "—"}</TableCell>
                        <TableCell>{bucket.status}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
                </TableContainer>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}
    </Stack>
  );
}
