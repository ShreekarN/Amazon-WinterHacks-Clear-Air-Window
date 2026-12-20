import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Button,
  Chip,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
} from "@mui/material";
import { DateTimePicker } from "@mui/x-date-pickers/DateTimePicker";
import type { Dayjs } from "dayjs";
import { useState } from "react";
import { apiGet } from "../../api/client";
import type { CandidateLocation, LocationPreset } from "../../types";
import { ACTIVITIES, COMPARISON_MODES, CPCB_PM25_BANDS, activityMeta } from "../../utils/airQuality";

export function ActivityTypeSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  const meta = activityMeta(value);
  return (
    <Box>
      <Typography variant="subtitle2" sx={{ mb: 1 }}>
        Activity
      </Typography>
      <ToggleButtonGroup
        exclusive
        value={value}
        onChange={(_, next) => next && onChange(next)}
        size="small"
        sx={{ flexWrap: "wrap" }}
      >
        {ACTIVITIES.map((item) => (
          <ToggleButton key={item.id} value={item.id}>
            {item.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
        {meta.hint}
      </Typography>
    </Box>
  );
}

export function ActivityDurationSelector({
  value,
  onChange,
  activity,
}: {
  value: number;
  onChange: (value: number) => void;
  activity?: string;
}) {
  const label =
    activity === "running"
      ? "How long will you run?"
      : activity === "walking"
        ? "How long will you walk?"
        : activity === "cricket"
          ? "Practice session length"
          : activity === "event"
            ? "Event duration"
            : "How long will you be outdoors?";
  return (
    <FormControl fullWidth size="small">
      <InputLabel id="duration-label">{label}</InputLabel>
      <Select
        labelId="duration-label"
        label={label}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
      >
        {[1, 2, 3, 4, 5, 6].map((hours) => (
          <MenuItem key={hours} value={hours}>
            {hours} hour{hours > 1 ? "s" : ""}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
}

export function ActivitySpecificControls({
  activity,
  preferredRouteKm,
  onPreferredRouteKm,
}: {
  activity: string;
  preferredRouteKm: number;
  onPreferredRouteKm: (value: number) => void;
}) {
  if (activity === "running") {
    return (
      <Box>
        <Typography variant="subtitle2" sx={{ mb: 1 }}>
          Preferred running distance
        </Typography>
        <ToggleButtonGroup
          exclusive
          size="small"
          value={preferredRouteKm}
          onChange={(_, next) => next && onPreferredRouteKm(next)}
          sx={{ flexWrap: "wrap" }}
        >
          {[3, 5, 8, 10].map((km) => (
            <ToggleButton key={km} value={km}>
              {km} km
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
          Running compares venues and real pedestrian route distance against this preference. Regional forecasts are not
          street-level pollution.
        </Typography>
      </Box>
    );
  }
  if (activity === "walking") {
    return (
      <Typography variant="caption" color="text.secondary">
        Walking compares flexible start times, nearby parks and real pedestrian routes. A shorter route is listed first.
      </Typography>
    );
  }
  if (activity === "cricket") {
    return (
      <Typography variant="caption" color="text.secondary">
        Cricket compares sports grounds and looks for an uninterrupted practice session.
      </Typography>
    );
  }
  if (activity === "event") {
    return (
      <Typography variant="caption" color="text.secondary">
        Outdoor events use the selected duration, flag forecast increases, and can suggest postponement.
      </Typography>
    );
  }
  return null;
}

export function PollutionThresholdSelector({
  mode,
  onMode,
}: {
  mode: string;
  value?: number;
  onMode: (mode: string) => void;
  onChange?: (value: number) => void;
  onValidity?: (ok: boolean, message?: string) => void;
}) {
  return (
    <Stack spacing={1}>
      <Stack direction="row" alignItems="center" spacing={0.5}>
        <Typography variant="subtitle2">How should pollution be compared?</Typography>
        <Tooltip title="PM2.5 is fine airborne dust measured in µg/m³ (micrograms per cubic metre). CPCB Good to Severe bands are India 24-hour concentration categories, not hourly safety limits. A comparison target is only an analytical cutoff for this planner.">
          <IconButton size="small" aria-label="What PM2.5 and comparison targets mean">
            <InfoOutlinedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </Stack>
      <Typography variant="caption" color="text.secondary">
        Choose a pollution comparison target, or let the app find the lowest available pollution.
      </Typography>
      <ToggleButtonGroup
        exclusive
        fullWidth
        size="small"
        value={mode}
        onChange={(_, next) => {
          if (!next) return;
          onMode(next);
        }}
        sx={{ flexWrap: "wrap" }}
      >
        {COMPARISON_MODES.map((item) => (
          <ToggleButton key={item.id} value={item.id} sx={{ textTransform: "none", flex: "1 1 160px" }}>
            {item.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Accordion disableGutters elevation={0} sx={{ border: "1px solid #E2E8F0" }}>
        <AccordionSummary>
          <Typography variant="caption">CPCB 24-hour categories and comparison targets</Typography>
        </AccordionSummary>
        <AccordionDetails>
          <Typography variant="caption" color="text.secondary" display="block">
            µg/m³ means micrograms per cubic metre. CPCB categories below are India 24-hour PM2.5 concentration
            breakpoints, not official hourly AQI categories and not personal safety limits. If a category upper limit is
            used here, it is an hourly analytical comparison target only. Severe is shown for classification and is not a
            finite comparison target.
          </Typography>
          <Stack direction="row" flexWrap="wrap" gap={0.5} sx={{ mt: 1 }}>
            {CPCB_PM25_BANDS.map((band) => (
              <Chip key={band.id} size="small" variant="outlined" label={`${band.label} ${band.range}`} />
            ))}
          </Stack>
        </AccordionDetails>
      </Accordion>
    </Stack>
  );
}

export function TimeWindowPicker({
  start,
  end,
  onStart,
  onEnd,
}: {
  start: Dayjs;
  end: Dayjs;
  onStart: (value: Dayjs) => void;
  onEnd: (value: Dayjs) => void;
}) {
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
      <DateTimePicker ampm label="Earliest start" value={start} onChange={(value) => value && onStart(value)} />
      <DateTimePicker ampm label="Latest finish" value={end} onChange={(value) => value && onEnd(value)} />
    </Stack>
  );
}

export function LocationSelector({
  presets,
  grounds,
  selected,
  onAdd,
  onRemove,
  latitude,
  longitude,
  onLat,
  onLon,
  activity,
  onError,
}: {
  presets: LocationPreset[];
  grounds: LocationPreset[];
  selected: CandidateLocation[];
  onAdd: (location: CandidateLocation) => void;
  onRemove: (id: string) => void;
  latitude: string;
  longitude: string;
  onLat: (value: string) => void;
  onLon: (value: string) => void;
  activity?: string;
  onError?: (message: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<CandidateLocation[]>([]);
  const [searching, setSearching] = useState(false);

  const tryAdd = (location: CandidateLocation) => {
    if (selected.some((row) => row.id === location.id)) {
      onAdd(location);
      return;
    }
    if (selected.length >= 3) {
      onError?.("You can compare up to three places. Remove one before adding another.");
      return;
    }
    onAdd(location);
  };

  return (
    <Stack spacing={1.5}>
      <Typography variant="subtitle2">
        {activity === "cricket"
          ? "Sports grounds to compare"
          : activity === "running"
            ? "Running venues to compare"
            : activity === "walking"
              ? "Walking places to compare"
              : activity === "event"
                ? "Event venues to compare"
                : "Places in Delhi NCR"}
      </Typography>
      <Typography variant="caption" color="text.secondary">
        Choose up to three real places. Search by name, click the map, or use coordinates.
      </Typography>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField
          size="small"
          fullWidth
          label="Search for a place"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Button
          variant="outlined"
          disabled={searching || query.trim().length < 2}
          onClick={async () => {
            setSearching(true);
            try {
              const payload = await apiGet<{ results: CandidateLocation[] }>("/api/v1/locations/search", {
                q: query.trim(),
              });
              setResults(payload.results || []);
              if (!(payload.results || []).length) onError?.("No matching place was found. Try a more specific name.");
            } catch (err) {
              onError?.(err instanceof Error ? err.message : "Place search failed.");
            } finally {
              setSearching(false);
            }
          }}
        >
          {searching ? "Searching…" : "Search"}
        </Button>
      </Stack>
      <Typography variant="caption" color="text.secondary">
        Place search © OpenStreetMap contributors, via Nominatim.
      </Typography>
      {results.length > 0 && (
        <Stack direction="row" flexWrap="wrap" gap={1}>
          {results.map((item) => (
            <Chip key={item.id} label={item.name} onClick={() => tryAdd(item)} variant="outlined" />
          ))}
        </Stack>
      )}
      <Stack direction="row" flexWrap="wrap" gap={1}>
        {[...grounds, ...presets]
          .filter((item) => {
            if (!activity || activity === "other") return true;
            const kinds = item.venue_kinds || [];
            if (!kinds.length) return true;
            if (activity === "cricket") return kinds.includes("stadium") || kinds.includes("ground");
            if (activity === "running" || activity === "walking") return kinds.includes("park") || kinds.includes("landmark");
            if (activity === "event") return kinds.includes("stadium") || kinds.includes("landmark") || kinds.includes("ground");
            return true;
          })
          .map((item) => (
          <Chip
            key={item.id}
            label={item.name}
            onClick={() =>
              tryAdd({ id: item.id, name: item.name, latitude: item.latitude, longitude: item.longitude })
            }
            color={selected.some((row) => row.id === item.id) ? "primary" : "default"}
            variant={selected.some((row) => row.id === item.id) ? "filled" : "outlined"}
          />
        ))}
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <TextField size="small" label="Latitude" value={latitude} onChange={(e) => onLat(e.target.value)} />
        <TextField size="small" label="Longitude" value={longitude} onChange={(e) => onLon(e.target.value)} />
        <Button
          variant="outlined"
          onClick={() => {
            if (!latitude.trim() || !longitude.trim()) {
              onError?.("Enter both latitude and longitude. Empty coordinates are not treated as zero.");
              return;
            }
            const lat = Number(latitude);
            const lon = Number(longitude);
            if (!Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
              onError?.("Latitude must be between -90 and 90, and longitude between -180 and 180.");
              return;
            }
            tryAdd({
              id: `custom-${lat.toFixed(4)}-${lon.toFixed(4)}`,
              name: `Custom ${lat.toFixed(3)}, ${lon.toFixed(3)}`,
              latitude: lat,
              longitude: lon,
            });
          }}
        >
          Add coordinates
        </Button>
        <Button
          variant="text"
          onClick={() => {
            if (!navigator.geolocation) {
              onError?.("This browser cannot share your current location.");
              return;
            }
            navigator.geolocation.getCurrentPosition(
              (pos) => {
                tryAdd({
                  id: "browser-location",
                  name: "My current location",
                  latitude: pos.coords.latitude,
                  longitude: pos.coords.longitude,
                });
              },
              () => onError?.("Location permission was denied or unavailable. You can still search or click the map."),
            );
          }}
        >
          Use my location
        </Button>
      </Stack>
      <CandidateLocationList selected={selected} onRemove={onRemove} />
    </Stack>
  );
}

export function CandidateLocationList({
  selected,
  onRemove,
}: {
  selected: CandidateLocation[];
  onRemove: (id: string) => void;
}) {
  return (
    <Stack direction="row" flexWrap="wrap" gap={1}>
      {selected.map((item) => (
        <Chip key={item.id} label={item.name} onDelete={() => onRemove(item.id)} color="secondary" />
      ))}
    </Stack>
  );
}
