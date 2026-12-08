import { useQuery } from "@tanstack/react-query";
import { api } from "./client";
import type { CarParkType } from "./types";

const LIVE_REFRESH_MS = 30_000;

export const useMeta = () =>
  useQuery({ queryKey: ["meta"], queryFn: api.meta, refetchInterval: LIVE_REFRESH_MS });

export const useCarParks = (type?: CarParkType) =>
  useQuery({
    queryKey: ["carparks", type ?? "all"],
    queryFn: () => api.carParks(type),
    refetchInterval: LIVE_REFRESH_MS,
  });

export const useCarPark = (id: string | undefined) =>
  useQuery({
    queryKey: ["carpark", id],
    queryFn: () => api.carPark(id!),
    enabled: !!id,
    refetchInterval: LIVE_REFRESH_MS,
  });

export const useForecast = (id: string | undefined, date: string, start: string, end: string) =>
  useQuery({
    queryKey: ["forecast", id, date, start, end],
    queryFn: () => api.forecast(id!, date, start, end),
    enabled: !!id,
    placeholderData: (prev) => prev,
  });
