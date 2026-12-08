import { useEffect, useState } from "react";
import type { LatLngTuple } from "../api/types";
import { WARSAW_CENTER, distanceKm } from "./format";

const MAX_DISTANCE_FROM_WARSAW_KM = 40;

/** Browser geolocation; null until allowed, or when the user is not near Warsaw. */
export function useGeolocation(): LatLngTuple | null {
  const [pos, setPos] = useState<LatLngTuple | null>(null);
  useEffect(() => {
    if (!("geolocation" in navigator)) return;
    navigator.geolocation.getCurrentPosition(
      (p) => {
        const here: LatLngTuple = [p.coords.latitude, p.coords.longitude];
        setPos(distanceKm(here, WARSAW_CENTER) <= MAX_DISTANCE_FROM_WARSAW_KM ? here : null);
      },
      () => setPos(null),
      { timeout: 5000, maximumAge: 300_000 },
    );
  }, []);
  return pos;
}
