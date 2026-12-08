import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Forecast, HistoryPoint } from "../api/types";
import { hhmm, isoDate, pct } from "../lib/format";

interface Row {
  time: string;
  predicted: number;
  typical: number;
  measured?: number;
  freeSpaces: number;
}

/** Average the measurements from the forecast's day into its 30-minute slots. */
function measuredBySlot(history: HistoryPoint[], day: string): Map<string, number> {
  const acc = new Map<string, number[]>();
  for (const h of history) {
    const d = new Date(h.observedAt);
    if (isoDate(d) !== day) continue;
    const slot = `${String(d.getHours()).padStart(2, "0")}:${d.getMinutes() < 30 ? "00" : "30"}`;
    acc.set(slot, [...(acc.get(slot) ?? []), h.occupancy]);
  }
  return new Map([...acc].map(([k, v]) => [k, v.reduce((a, b) => a + b, 0) / v.length]));
}

function ChartTooltip({ active, payload }: { active?: boolean; payload?: { payload: Row }[] }) {
  if (!active || !payload?.length) return null;
  const r = payload[0].payload;
  return (
    <div className="tooltip">
      <div className="eyebrow">{r.time} · predicted</div>
      <b>
        {pct(r.predicted)} full · {r.freeSpaces} spaces left
      </b>
      {r.measured !== undefined && <div className="small">Measured: {pct(r.measured)}</div>}
      <div className="small" style={{ color: "#b9c6d6" }}>
        Typical: {pct(r.typical)}
      </div>
    </div>
  );
}

export function ForecastChart({ forecast, history }: { forecast: Forecast; history?: HistoryPoint[] }) {
  const measured = history ? measuredBySlot(history, forecast.date) : new Map<string, number>();
  const rows: Row[] = forecast.points.map((p) => ({
    time: hhmm(p.time),
    predicted: p.predicted,
    typical: p.typical,
    freeSpaces: p.freeSpaces,
    measured: measured.get(hhmm(p.time)),
  }));

  return (
    <ResponsiveContainer width="100%" height={380}>
      <ComposedChart data={rows} margin={{ top: 20, right: 10, left: -10, bottom: 0 }}>
        <defs>
          <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0B57C2" stopOpacity={0.22} />
            <stop offset="100%" stopColor="#0B57C2" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#DFE5EC" strokeDasharray="4 4" vertical={false} />
        <XAxis dataKey="time" interval={3} tick={{ fill: "#8A99A8", fontSize: 12 }} axisLine={false} tickLine={false} />
        <YAxis
          domain={[0, 1]}
          ticks={[0, 0.25, 0.5, 0.75, 1]}
          tickFormatter={(v: number) => pct(v)}
          tick={{ fill: "#8A99A8", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <ReferenceArea
          x1={hhmm(forecast.windowStart)}
          x2={hhmm(forecast.windowEnd)}
          fill="#D6E4F7"
          fillOpacity={0.45}
          stroke="#2F7FBF"
          strokeDasharray="4 4"
        />
        <Tooltip content={<ChartTooltip />} />
        <Area
          type="monotone"
          dataKey="predicted"
          stroke="#0B57C2"
          strokeWidth={3}
          fill="url(#fill)"
          activeDot={{ r: 6, stroke: "#0B57C2", strokeWidth: 3, fill: "#fff" }}
          isAnimationActive={false}
        />
        <Line type="monotone" dataKey="typical" stroke="#8A99A8" strokeWidth={2} strokeDasharray="6 5" dot={false} isAnimationActive={false} />
        <Line type="monotone" dataKey="measured" stroke="#F2A63B" strokeWidth={3} strokeDasharray="1 5" strokeLinecap="round" dot={false} connectNulls={false} isAnimationActive={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
