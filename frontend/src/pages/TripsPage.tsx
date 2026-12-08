import { useMutation } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Marker, Polyline, Tooltip } from "react-leaflet";
import { Link, useSearchParams } from "react-router";
import { ApiError, api } from "../api/client";
import type { LatLngTuple, PlaceQuery, TripMode, TripOption } from "../api/types";
import { LocateIcon, RouteIcon } from "../components/Icons";
import { ParkingMap, pinIcon } from "../components/ParkingMap";
import { PlaceSearch } from "../components/PlaceSearch";
import { STATUS_HEX, clockTime, pct } from "../lib/format";
import { useGeolocation } from "../lib/useGeolocation";

const MODES: { label: string; value: TripMode }[] = [
  { label: "Car + P+R", value: "park_and_ride" },
  { label: "Car only", value: "car_only" },
];
const MY_LOCATION = "My location";
const DEFAULT_ORIGIN = "Ursynów, Metro Imielin";
const LEG_ICON = { drive: "🚗", transit: "🚇", walk: "🚶" } as const;

function optionSummary(o: TripOption) {
  return o.legs
    .map((l) => (l.kind === "drive" ? `${l.minutes} min drive` : l.kind === "transit" ? `${l.minutes} min ${l.label.split(" ")[0].toLowerCase()}` : `${l.minutes} min walk`))
    .join(" + ");
}

export function TripsPage() {
  const [params, setParams] = useSearchParams();
  const geo = useGeolocation();
  const [origin, setOrigin] = useState(DEFAULT_ORIGIN);
  const [destination, setDestination] = useState(params.get("to") ?? "");
  const [mode, setMode] = useState<TripMode>("park_and_ride");
  const [selected, setSelected] = useState(0);

  useEffect(() => {
    if (geo && origin === DEFAULT_ORIGIN) setOrigin(MY_LOCATION);
  }, [geo, origin]);

  const plan = useMutation({
    mutationFn: (vars: { origin: PlaceQuery; destination: PlaceQuery; mode: TripMode }) =>
      api.planTrip(vars.origin, vars.destination, vars.mode),
    onSuccess: () => setSelected(0),
  });

  const submit = (to = destination, m = mode) => {
    if (!to.trim()) return;
    const from: PlaceQuery =
      origin === MY_LOCATION && geo ? { query: MY_LOCATION, point: { lat: geo[0], lng: geo[1] } } : { query: origin };
    setParams({ to }, { replace: true });
    plan.mutate({ origin: from, destination: { query: to }, mode: m });
  };

  // plan immediately when arriving from the map search (?to=...)
  useEffect(() => {
    if (params.get("to")) submit(params.get("to")!);
  }, []);

  const result = plan.data;
  const option = result?.options[selected];
  const focus = useMemo<LatLngTuple[]>(() => {
    if (!result) return [];
    const pts: LatLngTuple[] = [
      [result.origin.lat, result.origin.lng],
      [result.destination.lat, result.destination.lng],
    ];
    if (option) pts.push([option.carPark.lat, option.carPark.lng]);
    return pts;
  }, [result, option]);

  const drive = option?.legs.find((l) => l.kind === "drive");
  const transit = option?.legs.find((l) => l.kind === "transit");
  const walkMin = option?.legs.filter((l) => l.kind === "walk").reduce((a, l) => a + l.minutes, 0) ?? 0;
  const totalCo2 = option?.co2SavedKg ?? 0;

  return (
    <div className="layout">
      <aside className="sidebar">
        <Link to="/" className="back-link">
          ← Back to map
        </Link>
        <div>
          <div className="eyebrow">Route planner</div>
          <h1 className="title">Park, then ride</h1>
          <p className="subtitle" style={{ marginTop: 6 }}>
            We compare car parks along your route and add the metro, train or tram leg.
          </p>
        </div>

        <div className="section-label">From</div>
        <div className="origin-row">
          <div style={{ flex: 1 }}>
            <PlaceSearch ariaLabel="Origin" value={origin} onChange={setOrigin} icon={<span style={{ color: "var(--blue)" }}>●</span>} />
          </div>
          {geo && (
            <button type="button" className="icon-btn" title="Use my location" onClick={() => setOrigin(MY_LOCATION)}>
              <LocateIcon />
            </button>
          )}
        </div>
        <div className="section-label">To</div>
        <PlaceSearch
          ariaLabel="Destination"
          placeholder="e.g. Plac Defilad 1, Politechnika, Marszałkowska 10"
          value={destination}
          onChange={setDestination}
          onSubmit={(v) => submit(v)}
          onPick={(p) => submit(p.name)}
          icon={<span style={{ color: "var(--red)" }}>◆</span>}
        />
        <div className="segmented" role="tablist">
          {MODES.map((m) => (
            <button
              key={m.value}
              type="button"
              role="tab"
              aria-selected={mode === m.value}
              className={mode === m.value ? "active" : ""}
              onClick={() => {
                setMode(m.value);
                if (destination) submit(destination, m.value);
              }}
            >
              {m.label}
            </button>
          ))}
        </div>
        <button className="btn" type="button" disabled={!destination.trim() || plan.isPending} onClick={() => submit()}>
          {plan.isPending ? "Planning…" : "Find car parks"}
        </button>

        {plan.isError && (
          <div className="error">
            {plan.error instanceof ApiError ? plan.error.message : "Could not plan the trip."}
          </div>
        )}

        {result && (
          <>
            <div className="row">
              <span className="section-label">
                {result.options.length} car parks {mode === "car_only" ? "near your destination" : "on your route"}
              </span>
              <span className="small" style={{ fontWeight: 600 }}>
                Sort: time + free spaces
              </span>
            </div>
            {result.options.length === 0 && <div className="empty">No car parks found for this trip.</div>}
            <div className="list">
              {result.options.map((o, i) => (
                <button
                  key={o.carPark.id}
                  type="button"
                  className={`card park-card option ${i === selected ? "selected" : ""}`}
                  onClick={() => setSelected(i)}
                >
                  <span className="radio" />
                  <div>
                    <div className="park-name">
                      {o.carPark.name}
                      {i === 0 && <span className="best-tag">BEST</span>}
                    </div>
                    <div className="small muted" style={{ margin: "4px 0" }}>
                      {optionSummary(o)}
                    </div>
                    <div className="small">
                      <span style={{ color: STATUS_HEX[o.expectedStatus] }}>●</span>{" "}
                      <b>{o.expectedFreeSpaces} free</b>
                      <span className="muted"> · {pct(o.expectedFreeSpaces / o.carPark.capacity)} available on arrival</span>
                    </div>
                  </div>
                  <div className="option-time">
                    <b>{o.totalMinutes} min</b>
                    <div className="small muted">arrive {clockTime(o.arriveAt)}</div>
                  </div>
                </button>
              ))}
            </div>
            {option && totalCo2 > 0 && (
              <p className="footnote">
                Estimated saving: {totalCo2.toFixed(1)} kg CO₂ compared with driving all the way to the destination.
              </p>
            )}
            <p className="footnote">
              Routing: {result.routingSource === "osrm" ? "OSRM road network + rush-hour factor" : "offline estimate"}
              ; transit times are estimates.
            </p>
          </>
        )}
      </aside>

      <section className="main">
        <ParkingMap
          parks={result ? result.options.map((o) => o.carPark) : []}
          selectedId={option?.carPark.id}
          onSelect={(pid) => setSelected(result!.options.findIndex((o) => o.carPark.id === pid))}
          markerText={(p) => `P · ${result?.options.find((o) => o.carPark.id === p.id)?.expectedFreeSpaces ?? ""}`}
          focus={focus}
        >
          {result && (
            <>
              <Marker position={[result.origin.lat, result.origin.lng]} icon={pinIcon("#0B57C2")}>
                <Tooltip direction="bottom" offset={[0, 10]} permanent>
                  {result.origin.name}
                </Tooltip>
              </Marker>
              <Marker position={[result.destination.lat, result.destination.lng]} icon={pinIcon("#E1554B")}>
                <Tooltip direction="top" offset={[0, -10]} permanent>
                  {result.destination.name.split(",")[0]} · destination
                </Tooltip>
              </Marker>
            </>
          )}
          {option?.legs.map(
            (leg, i) =>
              leg.geometry.length > 1 && (
                <Polyline
                  key={`${option.carPark.id}-${i}`}
                  positions={leg.geometry}
                  pathOptions={
                    leg.kind === "drive"
                      ? { color: "#0B57C2", weight: 5, opacity: 0.9 }
                      : { color: "#0F1E33", weight: 4, dashArray: "2 10", lineCap: "round" }
                  }
                />
              ),
          )}
        </ParkingMap>

        {option && drive && (
          <>
            <div className="map-overlay overlay-chip" style={{ left: 24, top: 24, padding: "12px 16px" }}>
              <RouteIcon color="var(--blue)" />
              <div>
                <div className="eyebrow" style={{ fontSize: 11 }}>
                  Fastest combined route
                </div>
                <div style={{ fontSize: 18, fontWeight: 700 }}>
                  {option.totalMinutes} min · {drive.distanceKm} km by car
                </div>
              </div>
            </div>
            <div className="map-overlay legs overlay-chip">
              <span>
                {LEG_ICON.drive} <b>{drive.minutes} min</b>
              </span>
              {transit && (
                <span>
                  {LEG_ICON.transit} <b>{transit.minutes} min</b>
                </span>
              )}
              <span>
                {LEG_ICON.walk} <b>{walkMin} min</b>
              </span>
            </div>
            <div className="map-overlay trip-card">
              <div className="eyebrow" style={{ fontSize: 11 }}>
                Your trip
              </div>
              <h3>Arrive {clockTime(option.arriveAt)}</h3>
              <p className="small muted">
                Leave {clockTime(option.departAt)} · {option.carPark.name}
                {transit && ` · ${transit.label}`}
              </p>
              <div className="row" style={{ marginTop: 10 }}>
                <span className="pill" style={{ flex: 1 }}>
                  {option.expectedFreeSpaces} free spaces expected
                </span>
                <Link className="badge" style={{ color: "var(--text)" }} to={`/forecast/${option.carPark.id}`}>
                  Forecast →
                </Link>
              </div>
            </div>
          </>
        )}
        {!result && !plan.isPending && (
          <div className="map-overlay overlay-chip" style={{ left: 24, top: 24 }}>
            Enter a destination to compare car parks.
          </div>
        )}
      </section>
    </div>
  );
}
