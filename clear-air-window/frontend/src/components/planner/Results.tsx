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
import { CustomLegend } from "../charts/ChartBits";
import { CHART_MARGIN, axisTitle } from "../charts/chartUtils";
import type { ActivityWindow, LocationAnalysis, RecommendationResponse } from "../../types";
import { activityMeta } from "../../utils/airQuality";
import { formatLocal, formatPm, reliabilityLabel } from "../../utils/format";

export function RecommendationCard({ data }: { data: RecommendationResponse }) {
  const window = data.recommended_window;
  const tied =
    data.recommendation_status === "tied" ||
    (!data.recommended_location && ((data.tied_locations?.length || 0) > 0 || (data.ties?.length || 0) > 0));
  const locationName = tied
    ? "No single location could be reliably distinguished"
    : data.recommended_location?.name || "Recommended place unavailable";
  return (
    <Card sx={{ background: "linear-gradient(180deg, #F0FDFA 0%, #FFFFFF 55%)" }}>
      <CardContent>
        <Typography variant="h1">{locationName}</Typography>
        <Typography color="text.secondary" sx={{ mt: 0.5 }}>
          {data.activity_type ? activityMeta(data.activity_type).label : "Outdoor activity"}
          {tied
            ? ` · ${(data.tied_locations || []).map((row) => row.name).join(", ") || data.ties.join(", ")}`
            : ""}
        </Typography>
        {window ? (
          <Typography variant="h2" sx={{ mt: 1.5, color: "primary.main" }}>
            {formatLocal(window.start)} – {formatLocal(window.end)}
          </Typography>
        ) : (
          <Alert severity="warning" sx={{ mt: 2 }}>
            A complete activity window could not be calculated.
          </Alert>
        )}
        {window && (
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mt: 2 }}>
            <BoxValue label="Forecast average" value={formatPm(window.average_pm25)} />
            <BoxValue label="Forecast peak" value={formatPm(window.maximum_pm25)} />
            <BoxValue label="Evidence reliability" value={reliabilityLabel(data.observation_reliability)} />
          </Stack>
        )}
        {data.recommendation_status === "uncertain" && (
          <Alert severity="warning" sx={{ mt: 2 }}>
            Supporting evidence is not strong enough for a definitive place recommendation. The lowest forecast window is
            shown as a comparison only.
          </Alert>
        )}
        {data.threshold_notice && (
          <Alert severity="warning" sx={{ mt: 2 }}>
            {data.threshold_notice} The selected comparison target was not relaxed. The lowest available window is not
            described as safe.
          </Alert>
        )}
        {data.postponement?.suggested && data.activity_type !== "event" && (
          <Alert severity="info" sx={{ mt: 2 }}>
            {data.postponement.reason}
            {data.postponement.outside_selected_range
              ? " This later period is outside the time range you originally selected."
              : ""}
          </Alert>
        )}
        <Typography variant="caption" display="block" sx={{ mt: 2 }}>
          {data.disclaimer}
        </Typography>
      </CardContent>
    </Card>
  );
}

function BoxValue({ label, value }: { label: string; value: string }) {
  return (
    <Stack>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="h3">{value}</Typography>
    </Stack>
  );
}

export function RecommendationExplanation({ data }: { data: RecommendationResponse }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Why this window</Typography>
        <Stack spacing={1} sx={{ mt: 1.5 }}>
          {data.reasons.map((reason) => (
            <Typography key={reason}>• {reason}</Typography>
          ))}
        </Stack>
        <Typography variant="h3" sx={{ mt: 2 }}>
          Limitations
        </Typography>
        <Stack spacing={1} sx={{ mt: 1 }}>
          {data.limitations.map((item) => (
            <Typography key={item} color="text.secondary">
              • {item}
            </Typography>
          ))}
        </Stack>
      </CardContent>
    </Card>
  );
}

export function ActivityWindowChart({
  analysis,
  threshold,
  activity,
  duration,
}: {
  analysis?: LocationAnalysis;
  threshold?: number;
  activity?: string;
  duration?: number;
}) {
  const hourly = analysis?.forecast.hourly || [];
  const calibrated = analysis?.forecast.calibrated_hourly || [];
  const window = analysis?.best_window;
  const calibratedByTime = new Map(calibrated.map((row) => [row.valid_time, row.calibrated_pm25]));
  const chartData = hourly.map((row) => ({
    time: formatLocal(row.valid_time),
    pm25: row.value_ug_m3 ?? row.pm25,
    calibrated: calibratedByTime.get(row.valid_time),
    iso: row.valid_time,
  }));
  const showCalibrated = calibrated.length > 0;
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Hourly pollution forecast</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          The shaded block is the recommended {duration || ""}-hour {activity ? activityMeta(activity).label.toLowerCase() : "activity"} window.
        </Typography>
        <CustomLegend
          items={[
            ...(window
              ? [
                  { label: "Recommended activity window", color: "#99F6E4", kind: "area" as const },
                  { label: "Window start and end", color: "#0F766E" },
                ]
              : []),
            ...(threshold != null
              ? [{ label: `Comparison target ${threshold} µg/m³`, color: "#B45309", kind: "dashed" as const }]
              : []),
          ]}
        />
        <ResponsiveContainer width="100%" height={360}>
          <LineChart data={chartData} margin={CHART_MARGIN}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" interval="preserveStartEnd" minTickGap={28} tick={{ fontSize: 11 }} label={axisTitle("Date and time (IST)", "x")} />
            <YAxis width={92} tick={{ fontSize: 11 }} label={axisTitle("PM2.5 (µg/m³)", "y")} />
            <Tooltip formatter={(value) => (value == null ? ["Missing", "PM2.5"] : [`${value} µg/m³`, "PM2.5"])} />
            <Legend verticalAlign="top" height={28} />
            {window && (
              <>
                <ReferenceArea
                  x1={formatLocal(window.start)}
                  x2={formatLocal(window.end)}
                  fill="#99F6E4"
                  fillOpacity={0.35}
                />
                <ReferenceLine x={formatLocal(window.start)} stroke="#0F766E" />
                <ReferenceLine x={formatLocal(window.end)} stroke="#0F766E" />
              </>
            )}
            {threshold != null && (
              <ReferenceLine y={threshold} stroke="#B45309" strokeDasharray="4 4" label={`Target ${threshold}`} />
            )}
            <Line type="monotone" dataKey="pm25" name="Regional forecast" stroke="#0F766E" dot={false} strokeWidth={2} connectNulls={false} />
            {showCalibrated && (
              <Line type="monotone" dataKey="calibrated" name="Locally calibrated estimate" stroke="#2563EB" dot={false} connectNulls={false} />
            )}
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

export function AlternativeWindowsTable({ windows }: { windows: ActivityWindow[] }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Alternative windows</Typography>
        <TableContainer sx={{ mt: 1, overflowX: "auto" }}>
          <Table size="small" sx={{ minWidth: 520 }}>
            <TableHead>
              <TableRow>
                <TableCell>Start</TableCell>
                <TableCell>End</TableCell>
                <TableCell>Average</TableCell>
                <TableCell>Peak</TableCell>
                <TableCell>Meets threshold</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {windows.map((row) => (
                <TableRow key={row.start}>
                  <TableCell>{formatLocal(row.start)}</TableCell>
                  <TableCell>{formatLocal(row.end)}</TableCell>
                  <TableCell>{formatPm(row.average_pm25)}</TableCell>
                  <TableCell>{formatPm(row.maximum_pm25)}</TableCell>
                  <TableCell>{row.meets_threshold == null ? "Not applied" : row.meets_threshold ? "Yes" : "No"}</TableCell>
                </TableRow>
              ))}
              {windows.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5}>No alternative complete windows were available.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent>
    </Card>
  );
}

export function LocationComparisonTable({ rows }: { rows: Record<string, unknown>[] }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h3">Location comparison</Typography>
        <TableContainer sx={{ mt: 1, overflowX: "auto" }}>
          <Table size="small" sx={{ minWidth: 640 }}>
            <TableHead>
              <TableRow>
                <TableCell>Location</TableCell>
                <TableCell>Best forecast average</TableCell>
                <TableCell>Station PM2.5</TableCell>
                <TableCell>Distance</TableCell>
                <TableCell>Reading age</TableCell>
                <TableCell>Reliability</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={String(row.location_id)}>
                  <TableCell>{String(row.name)}</TableCell>
                  <TableCell>{formatPm(row.best_average_pm25 as number)}</TableCell>
                  <TableCell>{formatPm(row.observation_pm25 as number)}</TableCell>
                  <TableCell>{row.distance_km == null ? "—" : `${row.distance_km} km`}</TableCell>
                  <TableCell>
                    {row.reading_age_minutes == null ? "—" : `${Math.round(Number(row.reading_age_minutes))} min`}
                  </TableCell>
                  <TableCell>{String(row.observation_reliability || "unavailable")}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent>
    </Card>
  );
}
