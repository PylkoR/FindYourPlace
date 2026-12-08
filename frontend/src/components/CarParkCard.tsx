import type { CarPark } from "../api/types";
import { STATION_ICON } from "../lib/format";
import { OccupancyBar, StatusBadge, occupancyBadgeText } from "./Status";

interface Props {
  park: CarPark;
  selected?: boolean;
  distanceKm?: number;
  onSelect?: (id: string) => void;
}

export function CarParkCard({ park, selected, distanceKm, onSelect }: Props) {
  const cur = park.current;
  return (
    <button
      type="button"
      className={`card park-card ${selected ? "selected" : ""}`}
      onClick={() => onSelect?.(park.id)}
      aria-pressed={selected}
    >
      <div className="row">
        <span className="park-name">{park.name}</span>
        {cur && <StatusBadge status={cur.status}>{occupancyBadgeText(cur)}</StatusBadge>}
      </div>
      <div className="row small muted" style={{ fontSize: 14 }}>
        <span>
          {cur ? (
            <>
              <b style={{ color: "var(--ink)" }}>{cur.freeSpaces}</b> of {park.capacity} spaces free
            </>
          ) : (
            "No live data"
          )}
        </span>
        {distanceKm !== undefined && <span>{distanceKm.toFixed(1)} km away</span>}
      </div>
      {cur && <OccupancyBar occupancy={cur.occupancy} status={cur.status} />}
      {park.stationName && (
        <div className="station">
          {STATION_ICON[park.stationMode ?? "bus"]} {park.stationWalkM} m to {park.stationName} ·{" "}
          {park.stationWalkMin} min walk
        </div>
      )}
    </button>
  );
}
