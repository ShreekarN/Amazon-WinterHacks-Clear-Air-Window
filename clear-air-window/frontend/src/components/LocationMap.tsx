import { Box, Typography } from "@mui/material";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMapEvents } from "react-leaflet";
import type { CandidateLocation, Station } from "../types";

const markerIcon = new L.Icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});

function ClickHandler({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({
    click(event) {
      onPick(event.latlng.lat, event.latlng.lng);
    },
  });
  return null;
}

interface Props {
  locations: CandidateLocation[];
  stations?: Station[];
  onPick: (lat: number, lon: number) => void;
}

export function LocationMap({ locations, stations = [], onPick }: Props) {
  const center: [number, number] = locations[0]
    ? [locations[0].latitude, locations[0].longitude]
    : [28.6139, 77.209];
  return (
    <Box>
      <Typography variant="caption" color="text.secondary">
        Click the map to add a candidate location. Map data © OpenStreetMap contributors.
      </Typography>
      <Box sx={{ height: 320, mt: 1, borderRadius: 2, overflow: "hidden", border: "1px solid #E2E8F0" }}>
        <MapContainer center={center} zoom={11} style={{ height: "100%", width: "100%" }} scrollWheelZoom>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <ClickHandler onPick={onPick} />
          {locations.map((location) => (
            <Marker key={location.id} position={[location.latitude, location.longitude]} icon={markerIcon}>
              <Popup>
                {location.name}
                <br />
                Candidate venue
              </Popup>
            </Marker>
          ))}
          {stations.map((station) => (
            <Marker key={station.station_id} position={[station.latitude, station.longitude]} icon={markerIcon}>
              <Popup>
                {station.name}
                <br />
                Monitoring station
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </Box>
    </Box>
  );
}
