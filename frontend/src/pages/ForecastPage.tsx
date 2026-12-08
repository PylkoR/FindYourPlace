import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api } from "../api/client";
import { useCarPark, useCarParks, useForecast } from "../api/hooks";
import { ForecastChart } from "../components/ForecastChart";
import { OccupancyBar, StatusBadge } from "../components/Status";
import { STATUS_META, hhmm, isoDate, longDate, pct, secondsAgo } from "../lib/format";

const FACTOR_COLORS: Record<string, string> = {
  history: "var(--blue)",
  holiday: "var(--blue-2)",
  live: "var(--amber)",
  demand: "var(--red)",
  weather: "var(--muted)",
};

export function ForecastPage() {
  const { id: routeId } = useParams();
  const navigate = useNavigate();
  const { data: parks = [] } = useCarParks();
  const id = routeId ?? parks[0]?.id;
  const { data: park } = useCarPark(id);

  const [date, setDate] = useState(isoDate(new Date()));
  const [start, setStart] = useState("08:00");
  const [end, setEnd] = useState("10:00");
  const isToday = date === isoDate(new Date());

  const { data: fc, isError, isFetching } = useForecast(id, date, start, end);
  const { data: history } = useQuery({
    queryKey: ["history", id],
    queryFn: () => api.history(id!, 18),
    enabled: !!id && isToday,
    refetchInterval: 60_000,
  });

  const qc = useQueryClient();
  const demand = useMutation({
    mutationFn: () => api.reportDemand(id!, date, start),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["forecast", id] }),
  });

  const cur = park?.current;

  return (
    <div className="layout">
      <aside className="sidebar">
        <Link to="/" className="back-link">
          ← Back to map
        </Link>
        <select
          className="select"
          aria-label="Car park"
          value={id ?? ""}
          onChange={(e) => navigate(`/forecast/${e.target.value}`)}
        >
          {parks.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        {park && (
          <div>
            <h1 className="title" style={{ fontSize: 26 }}>
              {park.name}
            </h1>
            <p className="subtitle">
              {park.capacity} spaces · {park.address}, Warsaw
            </p>
          </div>
        )}

        {cur && (
          <div className="card now-card">
            <div className="section-label" style={{ color: "var(--navy-2)" }}>
              Right now
            </div>
            <div className="row" style={{ margin: "8px 0 10px" }}>
              <div>
                <span className="now-free">{cur.freeSpaces}</span>
                <span className="muted"> / {cur.capacity} free</span>
              </div>
              <StatusBadge status={cur.status}>
                {cur.trend && cur.trend > 0.01 ? "▲ " : cur.trend && cur.trend < -0.01 ? "▼ " : ""}
                {STATUS_META[cur.status].label.toLowerCase()}
              </StatusBadge>
            </div>
            <OccupancyBar occupancy={cur.occupancy} status={cur.status} />
            <div className="row small muted" style={{ marginTop: 8 }}>
              <span>{pct(cur.occupancy)} occupied</span>
              <span>Updated {secondsAgo(cur.observedAt)}</span>
            </div>
          </div>
        )}

        <div className="section-label">Your arrival window</div>
        <div className="field-row">
          <div className="field">
            <label htmlFor="fc-date">Date</label>
            <input id="fc-date" type="date" value={date} onChange={(e) => e.target.value && setDate(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="fc-from">From</label>
            <input id="fc-from" type="time" step={1800} value={start} onChange={(e) => e.target.value && setStart(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="fc-to">To</label>
            <input id="fc-to" type="time" step={1800} value={end} onChange={(e) => e.target.value && setEnd(e.target.value)} />
          </div>
        </div>

        {fc && (
          <div>
            <div className="section-label" style={{ marginBottom: 4 }}>
              What affects this forecast
            </div>
            <div className="factor-list">
              {fc.factors.map((f) => (
                <div key={f.key} className="factor">
                  <span>
                    <i className="dot" style={{ background: FACTOR_COLORS[f.key] ?? "var(--muted)" }} />
                    {f.label}
                  </span>
                  <b>{f.value}</b>
                </div>
              ))}
            </div>
          </div>
        )}

        <div style={{ flex: 1 }} />
        <div className="row">
          <span className="toast">
            {demand.isSuccess && `Thanks! ${demand.data.reportsForSlot} driver(s) reported this slot.`}
            {demand.isError && "Could not save your report."}
          </span>
          <button className="btn" type="button" disabled={!id || demand.isPending} onClick={() => demand.mutate()}>
            I'll park here at {start}
          </button>
        </div>
        <p className="small muted">
          Predictions combine recency-weighted sensor history for the same day type, Polish public
          holidays, a live correction for today and drivers' reports.
        </p>
      </aside>

      <section className="main padded">
        {isError && <div className="error">Could not load the forecast.</div>}
        {fc && (
          <div className="chart-card">
            <div className="chart-head">
              <div>
                <h2>Predicted occupancy</h2>
                <p className="muted small" style={{ fontSize: 14, marginTop: 4 }}>
                  {park?.name} · {longDate(fc.date)} · every 30 minutes {isFetching && <span className="spinner" />}
                </p>
                <div className="legend">
                  <span>
                    <i /> Predicted occupancy
                  </span>
                  <span>
                    <i className="dash" /> {fc.dayLabel}
                  </span>
                  {isToday && (
                    <span>
                      <i className="dots" /> Measured today
                    </span>
                  )}
                </div>
              </div>
              <span className="pill">● {pct(fc.confidence)} confidence</span>
            </div>

            <ForecastChart forecast={fc} history={isToday ? history : undefined} />

            <div className="summary">
              <div className="card blue">
                <h4>Best time to arrive</h4>
                <div className="big">
                  {hhmm(fc.bestTime.start)} – {hhmm(fc.bestTime.end)}
                </div>
                <div className="small muted">
                  {pct(fc.bestTime.occupancy)} full · {fc.bestTime.freeSpaces}+ free spaces
                </div>
              </div>
              <div className="card amber">
                <h4>Busiest period</h4>
                <div className="big">
                  {hhmm(fc.busiest.start)} – {hhmm(fc.busiest.end)}
                </div>
                <div className="small muted">
                  Up to {pct(fc.busiest.occupancy)} full · {fc.busiest.freeSpaces} spaces left
                </div>
              </div>
              <div className="card blue">
                <h4>
                  Your window · {hhmm(fc.windowStart)}–{hhmm(fc.windowEnd)}
                </h4>
                <div className="big">{pct(fc.window.occupancy)} full on average</div>
                <div className="small muted">At least {fc.window.freeSpaces} spaces expected to stay free</div>
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
