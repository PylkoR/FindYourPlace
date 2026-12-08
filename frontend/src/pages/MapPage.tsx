import { useMemo, useState } from "react";
import { Marker } from "react-leaflet";
import { useNavigate } from "react-router";
import { useCarParks } from "../api/hooks";
import type { CarPark, CarParkType } from "../api/types";
import { CarParkCard } from "../components/CarParkCard";
import { CheckIcon, PinIcon } from "../components/Icons";
import { ParkingMap, pinIcon } from "../components/ParkingMap";
import { PlaceSearch } from "../components/PlaceSearch";
import { WARSAW_CENTER, distanceKm } from "../lib/format";
import { useGeolocation } from "../lib/useGeolocation";

const FILTERS: { label: string; value?: CarParkType }[] = [
  { label: "All car parks" },
  { label: "P+R", value: "pr" },
  { label: "City", value: "city" },
];

/** "Best option right now": plenty of free spaces, close to the user. */
function bestOption(parks: CarPark[], here: [number, number]): CarPark | undefined {
  return parks
    .filter((p) => p.current && p.current.status !== "full")
    .map((p) => ({ p, score: (p.current!.freeSpaces / p.capacity) * 10 - distanceKm(here, [p.lat, p.lng]) }))
    .sort((a, b) => b.score - a.score)[0]?.p;
}

export function MapPage() {
  const [filter, setFilter] = useState<CarParkType | undefined>();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [destination, setDestination] = useState("");
  const navigate = useNavigate();
  const geo = useGeolocation();
  const here = geo ?? WARSAW_CENTER;
  const { data: parks = [], isLoading, isError } = useCarParks(filter);

  const sorted = useMemo(
    () =>
      parks
        .map((p) => ({ park: p, km: distanceKm(here, [p.lat, p.lng]) }))
        .sort((a, b) => a.km - b.km),
    [parks, here],
  );
  const selected = parks.find((p) => p.id === selectedId);
  const best = useMemo(() => bestOption(parks, here), [parks, here]);
  const focus = selected ? [[selected.lat, selected.lng] as [number, number]] : [];

  const goPlan = (to: string) => to.trim() && navigate(`/trips?to=${encodeURIComponent(to.trim())}`);

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="eyebrow">Warsaw · Park &amp; Ride</div>
        <h1 className="title">Find a space before you leave</h1>
        <p className="subtitle">
          Live availability for P+R and city car parks, refreshed every 30 seconds.
        </p>
        <PlaceSearch
          ariaLabel="Destination"
          placeholder="Where are you going?"
          value={destination}
          onChange={setDestination}
          onSubmit={goPlan}
          onPick={(p) => goPlan(p.name)}
        />
        <div className="chips" role="group" aria-label="Car park type">
          {FILTERS.map((f) => (
            <button
              key={f.label}
              type="button"
              className={`chip ${filter === f.value ? "active" : ""}`}
              onClick={() => setFilter(f.value)}
            >
              {f.label}
            </button>
          ))}
        </div>

        {isError && <div className="error">Cannot reach the API. Is the backend running on port 8000?</div>}
        {isLoading && (
          <div className="empty">
            <span className="spinner" />
          </div>
        )}
        <div className="list">
          {sorted.map(({ park, km }) => (
            <CarParkCard
              key={park.id}
              park={park}
              distanceKm={geo ? km : undefined}
              selected={park.id === selectedId}
              onSelect={(id) => setSelectedId(id === selectedId ? null : id)}
            />
          ))}
        </div>
        {selected && (
          <button className="btn ghost" type="button" onClick={() => navigate(`/forecast/${selected.id}`)}>
            See forecast for {selected.name} →
          </button>
        )}
      </aside>

      <section className="main">
        <ParkingMap parks={parks} selectedId={selectedId} onSelect={setSelectedId} focus={focus}>
          {geo && <Marker position={geo} icon={pinIcon("#0B57C2")} title="You are here" />}
        </ParkingMap>
        <div className="map-overlay overlay-chip" style={{ left: 24, top: 24 }}>
          <CheckIcon color="var(--blue)" /> Showing {parks.length} car parks
          {geo ? " near you" : " in Warsaw"}
        </div>
        {best?.current && (
          <div className="map-overlay best-banner">
            <div className="icon">
              <PinIcon size={22} />
            </div>
            <div style={{ flex: 1 }}>
              <div className="eyebrow">Best option right now</div>
              <h3>
                {best.name} · {best.current.freeSpaces} free spaces
              </h3>
              <p>
                {best.stationWalkMin} min walk to {best.stationName} ·{" "}
                {distanceKm(here, [best.lat, best.lng]).toFixed(1)} km {geo ? "from you" : "from the centre"}
              </p>
            </div>
            <button className="btn blue" type="button" onClick={() => navigate(`/forecast/${best.id}`)}>
              Forecast
            </button>
            <button className="btn blue" type="button" onClick={() => setSelectedId(best.id)}>
              Show on map
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
