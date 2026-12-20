import { Alert, Box, Button, Card, CardContent, Grid, Skeleton, Snackbar, Stack, Typography } from "@mui/material";
import { LocalizationProvider } from "@mui/x-date-pickers/LocalizationProvider";
import { AdapterDayjs } from "@mui/x-date-pickers/AdapterDayjs";
import { useMutation } from "@tanstack/react-query";
import dayjs from "dayjs";
import { useMemo, useState } from "react";
import { apiPost } from "../api/client";
import { LocationMap } from "../components/LocationMap";
import {
  ActivityDurationSelector,
  ActivityTypeSelector,
  LocationSelector,
  PollutionThresholdSelector,
  TimeWindowPicker,
} from "../components/planner/Controls";
import {
  ActivityWindowChart,
  AlternativeWindowsTable,
  LocationComparisonTable,
  RecommendationCard,
  RecommendationExplanation,
} from "../components/planner/Results";
import { StationReliabilityCard } from "../components/StationReliabilityCard";
import { useAppConfig, usePresets } from "../hooks/useAppConfig";
import type { CandidateLocation, RecommendationResponse } from "../types";
import { activityMeta } from "../utils/airQuality";
import { allPlaces } from "../utils/places";

export function ActivityPlannerPage() {
  const config = useAppConfig();
  const presets = usePresets();
  const [activity, setActivity] = useState("cricket");
  const [duration, setDuration] = useState(2);
  const [threshold, setThreshold] = useState(60);
  const [start, setStart] = useState(dayjs().minute(0).second(0));
  const [end, setEnd] = useState(dayjs().minute(0).second(0).add(10, "hour"));
  const [selected, setSelected] = useState<CandidateLocation[]>([]);
  const [focused, setFocused] = useState<CandidateLocation | null>(null);
  const [lat, setLat] = useState("28.6129");
  const [lon, setLon] = useState("77.2295");
  const [error, setError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      apiPost<RecommendationResponse>("/api/v1/recommendations", {
        locations: selected,
        activity_type: activity,
        duration_hours: duration,
        earliest_start: start.toISOString(),
        latest_finish: end.toISOString(),
        timezone: config.data?.default_timezone || "Asia/Kolkata",
        threshold_pm25: threshold,
        minimum_recovery_hours: 12,
        allow_postponement: true,
      }),
    onError: (err: Error) => setError(err.message),
  });

  const addLocation = (location: CandidateLocation) => {
    setFocused(location);
    setSelected((current) => {
      if (current.some((row) => row.id === location.id)) return current;
      if (current.length >= 3) return current;
      return [...current, location];
    });
  };

  const winner = useMemo(() => {
    const data = mutation.data;
    if (!data?.locations || !data.recommended_location_id) return data?.locations?.[0];
    return data.locations.find((row) => row.location.id === data.recommended_location_id);
  }, [mutation.data]);

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <Stack spacing={2.5}>
        <Box>
          <Typography variant="h1">When and where is pollution relatively lower?</Typography>
          <Typography color="text.secondary" sx={{ mt: 1, maxWidth: 820 }}>
            Compare up to three outdoor locations. Recommendations combine forecast windows, station distance and
            freshness, historical patterns, recovery outlook and previous forecast performance. This is not a medical
            safety judgement.
          </Typography>
        </Box>
        <Grid container spacing={2}>
          <Grid item xs={12} md={5}>
            <Card>
              <CardContent>
                <Stack spacing={2}>
                  <ActivityTypeSelector
                    value={activity}
                    onChange={(next) => {
                      setActivity(next);
                      setDuration(activityMeta(next).defaultHours);
                    }}
                  />
                  <ActivityDurationSelector value={duration} onChange={setDuration} />
                  <PollutionThresholdSelector value={threshold} onChange={setThreshold} />
                  <TimeWindowPicker start={start} end={end} onStart={setStart} onEnd={setEnd} />
                  {presets.isLoading ? (
                    <Skeleton height={80} />
                  ) : (
                    <LocationSelector
                      presets={allPlaces(presets.data)}
                      grounds={[]}
                      selected={selected}
                      onAdd={addLocation}
                      onRemove={(id) => {
                        setSelected((rows) => rows.filter((row) => row.id !== id));
                        setFocused((current) => (current?.id === id ? null : current));
                      }}
                      latitude={lat}
                      longitude={lon}
                      onLat={setLat}
                      onLon={setLon}
                    />
                  )}
                  <LocationMap
                    locations={selected}
                    focusLocation={focused}
                    stations={winner?.stations}
                    onPick={(pickedLat, pickedLon) =>
                      addLocation({
                        id: `map-${pickedLat.toFixed(4)}-${pickedLon.toFixed(4)}`,
                        name: `Map pin ${pickedLat.toFixed(3)}, ${pickedLon.toFixed(3)}`,
                        latitude: pickedLat,
                        longitude: pickedLon,
                      })
                    }
                  />
                  {!start.isBefore(end) && (
                    <Alert severity="error">Earliest start must be before latest finish.</Alert>
                  )}
                  <Button
                    variant="contained"
                    size="large"
                    disabled={selected.length === 0 || mutation.isPending || !start.isBefore(end)}
                    onClick={() => mutation.mutate()}
                  >
                    {mutation.isPending ? "Assessing evidence…" : "Recommend a window"}
                  </Button>
                </Stack>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={7}>
            <Stack spacing={2}>
              {mutation.isPending && <Skeleton variant="rounded" height={180} />}
              {mutation.data && <RecommendationCard data={mutation.data} />}
              {mutation.data && <RecommendationExplanation data={mutation.data} />}
              {winner && <StationReliabilityCard assessment={winner.reliability} />}
              {!mutation.data && !mutation.isPending && (
                <Alert severity="info">
                  Choose places such as India Gate and Leisure Valley, Gurugram. The app compares forecast windows
                  and tells you how close and how recent the nearest air-quality station is.
                </Alert>
              )}
            </Stack>
          </Grid>
        </Grid>
        {winner && <ActivityWindowChart analysis={winner} threshold={threshold} activity={activity} duration={duration} />}
        {mutation.data && (
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <AlternativeWindowsTable windows={winner?.alternatives || []} />
            </Grid>
            <Grid item xs={12} md={6}>
              <LocationComparisonTable rows={mutation.data.comparison || []} />
            </Grid>
          </Grid>
        )}
      </Stack>
      <Snackbar open={Boolean(error)} autoHideDuration={6000} onClose={() => setError(null)} message={error} />
    </LocalizationProvider>
  );
}
