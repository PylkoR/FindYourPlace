import { NavLink } from "react-router";
import { useMeta } from "../api/hooks";
import { secondsAgo } from "../lib/format";
import { PinIcon } from "./Icons";

export function Header() {
  const { data: meta, isError } = useMeta();
  const label = isError
    ? "API offline"
    : meta
      ? `${meta.dataProvider === "simulated" ? "Simulated" : "Live"} data · ${secondsAgo(meta.lastUpdate)}`
      : "Connecting…";

  return (
    <header className="header">
      <NavLink to="/" className="brand" aria-label="Find Your Place – home">
        <div className="brand-logo">
          <PinIcon />
        </div>
        <div className="brand-text">
          Find Your <span>Place</span>
        </div>
      </NavLink>
      <nav className="nav">
        <NavLink to="/" end>
          Map
        </NavLink>
        <NavLink to="/forecast">Forecast</NavLink>
        <NavLink to="/trips">My trips</NavLink>
      </nav>
      <div className="header-spacer" />
      <div className={`live-pill ${isError ? "offline" : ""}`} title="Data refreshes every 30 s">
        <i className="live-dot" />
        <span>{label}</span>
      </div>
    </header>
  );
}
