// Mirrors backend/app/schemas.py (camelCase JSON).
export type Status = "available" | "filling" | "full" | "unknown";
export type CarParkType = "pr" | "city";

export interface Occupancy {
  freeSpaces: number;
  capacity: number;
  occupancy: number;
  status: Status;
  observedAt: string;
  trend: number | null;
}

export interface CarPark {
  id: string;
  name: string;
  type: CarParkType;
  address: string;
  lat: number;
  lng: number;
  capacity: number;
  stationName: string | null;
  stationMode: string | null;
  stationWalkM: number | null;
  stationWalkMin: number | null;
  current: Occupancy | null;
}

export interface HistoryPoint {
  observedAt: string;
  freeSpaces: number;
  occupancy: number;
}

export interface ForecastPoint {
  time: string;
  predicted: number;
  typical: number;
  freeSpaces: number;
}

export interface Period {
  start: string;
  end: string;
  occupancy: number;
  freeSpaces: number;
}

export interface Forecast {
  carParkId: string;
  date: string;
  dayLabel: string;
  windowStart: string;
  windowEnd: string;
  confidence: number;
  samples: number;
  points: ForecastPoint[];
  factors: { key: string; label: string; value: string }[];
  bestTime: Period;
  busiest: Period;
  window: Period;
  demandReports: number;
}

export interface GeocodeResult {
  name: string;
  lat: number;
  lng: number;
  source: "offline" | "nominatim";
}

export type LatLngTuple = [number, number];

export interface TripLeg {
  kind: "drive" | "transit" | "walk";
  minutes: number;
  distanceKm: number;
  label: string;
  geometry: LatLngTuple[];
}

export interface TripOption {
  carPark: CarPark;
  totalMinutes: number;
  departAt: string;
  arriveAt: string;
  legs: TripLeg[];
  expectedFreeSpaces: number;
  expectedStatus: Status;
  score: number;
  co2SavedKg: number;
}

export type TripMode = "park_and_ride" | "car_only";

export interface TripPlan {
  origin: GeocodeResult;
  destination: GeocodeResult;
  mode: TripMode;
  options: TripOption[];
  routingSource: "osrm" | "heuristic";
}

export interface PlaceQuery {
  query?: string;
  point?: { lat: number; lng: number };
}

export interface Meta {
  dataProvider: string;
  pollIntervalSeconds: number;
  lastUpdate: string | null;
  carParks: number;
  snapshots: number;
}
