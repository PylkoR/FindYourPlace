import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, type ReactNode } from "react";
import { MapContainer, Marker, TileLayer, useMap } from "react-leaflet";
import type { CarPark, LatLngTuple } from "../api/types";
import { STATUS_HEX, WARSAW_CENTER } from "../lib/format";

const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

function escapeHtml(s: string) {
  return s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

export function parkIcon(park: CarPark, selected: boolean, text?: string) {
  const status = park.current?.status ?? "unknown";
  const color = STATUS_HEX[status];
  const value = text ?? String(park.current?.freeSpaces ?? "–");
  return L.divIcon({
    className: "",
    iconSize: [0, 0],
    html: `<div class="marker ${selected ? "selected" : ""}">
      <div class="marker-bubble" style="background:${color}">${escapeHtml(value)}</div>
      <div class="marker-tail" style="border-top:8px solid ${color}"></div>
      <div class="marker-label">${escapeHtml(park.name)}</div>
    </div>`,
  });
}

export function pinIcon(color: string) {
  return L.divIcon({
    className: "",
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    html: `<div class="pin" style="background:${color}"></div>`,
  });
}

function FitBounds({ points, padding = 60 }: { points: LatLngTuple[]; padding?: number }) {
  const map = useMap();
  const key = JSON.stringify(points);
  useEffect(() => {
    if (points.length === 1) map.flyTo(points[0], 14, { duration: 0.6 });
    else if (points.length > 1) map.flyToBounds(L.latLngBounds(points), { padding: [padding, padding], duration: 0.6 });
  }, [key]);
  return null;
}

interface Props {
  parks: CarPark[];
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  focus?: LatLngTuple[];
  markerText?: (park: CarPark) => string;
  children?: ReactNode;
}

export function ParkingMap({ parks, selectedId, onSelect, focus = [], markerText, children }: Props) {
  const markers = useMemo(
    () => parks.map((p) => ({ park: p, icon: parkIcon(p, p.id === selectedId, markerText?.(p)) })),
    [parks, selectedId, markerText],
  );
  return (
    <MapContainer center={WARSAW_CENTER} zoom={12} className="map" zoomControl={false} attributionControl>
      <TileLayer className="tiles" url={TILE_URL} attribution={ATTRIBUTION} maxZoom={19} />
      {markers.map(({ park, icon }) => (
        <Marker
          key={park.id}
          position={[park.lat, park.lng]}
          icon={icon}
          zIndexOffset={park.id === selectedId ? 1000 : 0}
          eventHandlers={{ click: () => onSelect?.(park.id) }}
          title={park.name}
        />
      ))}
      {children}
      <FitBounds points={focus} />
    </MapContainer>
  );
}
