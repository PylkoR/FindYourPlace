import type { Occupancy, Status } from "../api/types";
import { STATUS_META, pct } from "../lib/format";

export function StatusBadge({ status, children }: { status: Status; children: React.ReactNode }) {
  const meta = STATUS_META[status];
  return (
    <span className="badge" style={{ color: meta.color, background: meta.tint }}>
      {children}
    </span>
  );
}

export function OccupancyBar({ occupancy, status }: { occupancy: number; status: Status }) {
  return (
    <div className="bar" role="meter" aria-valuenow={Math.round(occupancy * 100)} aria-valuemin={0} aria-valuemax={100}>
      <div style={{ width: pct(occupancy), background: STATUS_META[status].color }} />
    </div>
  );
}

/** "120 free" for available car parks, "83% full" otherwise – like in the mockups. */
export function occupancyBadgeText(o: Occupancy): string {
  return o.status === "available" ? `${o.freeSpaces} free` : `${pct(o.occupancy)} full`;
}
