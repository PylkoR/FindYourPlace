import type { Status } from "../api/types";

export const STATUS_META: Record<Status, { label: string; color: string; tint: string }> = {
  available: { label: "Available", color: "var(--blue)", tint: "var(--blue-tint)" },
  filling: { label: "Filling up", color: "var(--amber)", tint: "var(--amber-tint)" },
  full: { label: "Almost full", color: "var(--red)", tint: "var(--red-tint)" },
  unknown: { label: "No data", color: "var(--muted)", tint: "var(--line)" },
};

/** Hex values for places that cannot use CSS variables (Leaflet / SVG). */
export const STATUS_HEX: Record<Status, string> = {
  available: "#0B57C2",
  filling: "#F2A63B",
  full: "#E1554B",
  unknown: "#8A99A8",
};

export const pct = (value: number) => `${Math.round(value * 100)}%`;

/** "08:30:00" -> "08:30" */
export const hhmm = (t: string) => t.slice(0, 5);

export const clockTime = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

export function secondsAgo(iso: string | null | undefined, now = Date.now()): string {
  if (!iso) return "never";
  const s = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000));
  if (s < 60) return `${s} s ago`;
  const m = Math.round(s / 60);
  return m < 60 ? `${m} min ago` : `${Math.round(m / 60)} h ago`;
}

/** Local date as YYYY-MM-DD (not UTC, unlike toISOString). */
export function isoDate(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function longDate(iso: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

export function distanceKm(a: [number, number], b: [number, number]): number {
  const R = 6371;
  const toRad = (x: number) => (x * Math.PI) / 180;
  const dLat = toRad(b[0] - a[0]);
  const dLng = toRad(b[1] - a[1]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(a[0])) * Math.cos(toRad(b[0])) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export const STATION_ICON: Record<string, string> = { metro: "Ⓜ", rail: "🚆", tram: "🚋", bus: "🚌" };

export const WARSAW_CENTER: [number, number] = [52.2297, 21.0122];
