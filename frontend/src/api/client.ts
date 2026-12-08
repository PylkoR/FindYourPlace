import type {
  CarPark,
  CarParkType,
  Forecast,
  GeocodeResult,
  HistoryPoint,
  Meta,
  PlaceQuery,
  TripMode,
  TripPlan,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "/api";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : res.statusText;
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

const qs = (params: Record<string, string | number | boolean | undefined>) =>
  new URLSearchParams(
    Object.entries(params)
      .filter(([, v]) => v !== undefined)
      .map(([k, v]) => [k, String(v)]),
  ).toString();

export const api = {
  meta: () => request<Meta>("/meta"),
  carParks: (type?: CarParkType) => request<CarPark[]>(`/carparks?${qs({ type })}`),
  carPark: (id: string) => request<CarPark>(`/carparks/${id}`),
  history: (id: string, hours = 24) => request<HistoryPoint[]>(`/carparks/${id}/history?${qs({ hours })}`),
  forecast: (id: string, date: string, start: string, end: string) =>
    request<Forecast>(`/carparks/${id}/forecast?${qs({ date, start, end })}`),
  reportDemand: (id: string, date: string, arrivalTime: string) =>
    request<{ reportsForSlot: number }>(`/carparks/${id}/demand`, {
      method: "POST",
      body: JSON.stringify({ date, arrivalTime }),
    }),
  geocode: (q: string, online = false) => request<GeocodeResult[]>(`/geocode?${qs({ q, online })}`),
  planTrip: (origin: PlaceQuery, destination: PlaceQuery, mode: TripMode) =>
    request<TripPlan>("/trips/plan", {
      method: "POST",
      body: JSON.stringify({ origin, destination, mode }),
    }),
};
