import { Box, Typography } from "@mui/material";
import L from "leaflet";
import { useEffect } from "react";
import { MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";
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

function Recenter({ latitude, longitude }: { latitude: number; longitude: number }) {
  const map = useMap();
  useEffect(() => {
    map.flyTo([latitude, longitude], 13, { duration: 0.6 });
  }, [latitude, longitude, map]);
  return null;
}

interface Props {
  locations: CandidateLocation[];
  stations?: Station[];
  focusLocation?: CandidateLocation | null;
  onPick: (lat: number, lon: number) => void;
}

export function LocationMap({ locations, stations = [], focusLocation, onPick }: Props) {
  const focus = focusLocation || locations[locations.length - 1];
  const center: [number, number] = focus ? [focus.latitude, focus.longitude] : [28.6139, 77.209];
  return (
    <Box>
      <Typography variant="caption" color="text.secondary">
        Click the map to add a place. The map moves to the latest selected place. Map data © OpenStreetMap
        contributors.
      </Typography>
      <Box sx={{ height: 320, mt: 1, borderRadius: 2, overflow: "hidden", border: "1px solid #E2E8F0" }}>
        <MapContainer center={center} zoom={12} style={{ height: "100%", width: "100%" }} scrollWheelZoom>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <ClickHandler onPick={onPick} />
          {focus && <Recenter latitude={focus.latitude} longitude={focus.longitude} />}
          {locations.map((location) => (
            <Marker key={location.id} position={[location.latitude, location.longitude]} icon={markerIcon}>
              <Popup>
                {location.name}
                <br />
                Selected place
              </Popup>
            </Marker>
          ))}
          {stations.map((station) => (
            <Marker key={station.station_id} position={[station.latitude, station.longitude]} icon={markerIcon}>
              <Popup>
                {station.name}
                <br />
                Nearby air-quality station
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </Box>
    </Box>
  );
}
