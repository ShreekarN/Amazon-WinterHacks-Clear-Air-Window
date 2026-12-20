import {
  Box,
  Button,
  Chip,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { DateTimePicker } from "@mui/x-date-pickers/DateTimePicker";
import type { Dayjs } from "dayjs";
import type { CandidateLocation, LocationPreset } from "../../types";

const ACTIVITIES = [
  { id: "cricket", label: "Cricket practice" },
  { id: "running", label: "Running" },
  { id: "walking", label: "Walking" },
  { id: "event", label: "Outdoor event" },
  { id: "other", label: "Other" },
];

export function ActivityTypeSelector({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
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
    </Box>
  );
}

export function ActivityDurationSelector({
  value,
  onChange,
}: {
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <FormControl fullWidth size="small">
      <InputLabel id="duration-label">Duration</InputLabel>
      <Select
        labelId="duration-label"
        label="Duration"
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

export function PollutionThresholdSelector({
  value,
  onChange,
}: {
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <TextField
      label="PM2.5 comparison threshold (µg/m³)"
      type="number"
      size="small"
      fullWidth
      value={value}
      onChange={(event) => onChange(Number(event.target.value))}
      helperText="Analytical threshold, not an hourly medical safety limit."
    />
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
      <DateTimePicker label="Earliest start" value={start} onChange={(value) => value && onStart(value)} />
      <DateTimePicker label="Latest finish" value={end} onChange={(value) => value && onEnd(value)} />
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
}) {
  return (
    <Stack spacing={1.5}>
      <Typography variant="subtitle2">Preset locations</Typography>
      <Stack direction="row" flexWrap="wrap" gap={1}>
        {[...grounds, ...presets].map((item) => (
          <Chip
            key={item.id}
            label={item.name}
            onClick={() =>
              onAdd({ id: item.id, name: item.name, latitude: item.latitude, longitude: item.longitude })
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
            const lat = Number(latitude);
            const lon = Number(longitude);
            if (Number.isFinite(lat) && Number.isFinite(lon)) {
              onAdd({
                id: `custom-${lat.toFixed(4)}-${lon.toFixed(4)}`,
                name: `Custom ${lat.toFixed(3)}, ${lon.toFixed(3)}`,
                latitude: lat,
                longitude: lon,
              });
            }
          }}
        >
          Add coordinates
        </Button>
        <Button
          variant="text"
          onClick={() => {
            if (!navigator.geolocation) return;
            navigator.geolocation.getCurrentPosition((pos) => {
              onAdd({
                id: "browser-location",
                name: "My current location",
                latitude: pos.coords.latitude,
                longitude: pos.coords.longitude,
              });
            });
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
