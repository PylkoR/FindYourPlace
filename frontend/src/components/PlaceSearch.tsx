import { useEffect, useId, useState } from "react";
import { api } from "../api/client";
import type { GeocodeResult } from "../api/types";
import { SearchIcon } from "./Icons";

interface Props {
  value: string;
  onChange: (value: string) => void;
  onSubmit?: (value: string) => void;
  onPick?: (place: GeocodeResult) => void;
  placeholder?: string;
  icon?: React.ReactNode;
  ariaLabel: string;
}

/** Text field with offline-gazetteer autocomplete (no external calls per keystroke). */
export function PlaceSearch({ value, onChange, onSubmit, onPick, placeholder, icon, ariaLabel }: Props) {
  const [suggestions, setSuggestions] = useState<GeocodeResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const listId = useId();

  useEffect(() => {
    if (value.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      api
        .geocode(value, false)
        .then((r) => !ctrl.signal.aborted && setSuggestions(r))
        .catch(() => setSuggestions([]));
    }, 200);
    return () => {
      ctrl.abort();
      clearTimeout(t);
    };
  }, [value]);

  const pick = (p: GeocodeResult) => {
    onChange(p.name);
    onPick?.(p);
    setOpen(false);
  };

  return (
    <form
      className="search"
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        if (open && active >= 0 && suggestions[active]) pick(suggestions[active]);
        else onSubmit?.(value);
        setOpen(false);
      }}
    >
      <span className="search-icon">{icon ?? <SearchIcon />}</span>
      <input
        className="input"
        value={value}
        placeholder={placeholder}
        aria-label={ariaLabel}
        aria-autocomplete="list"
        aria-controls={listId}
        onChange={(e) => {
          onChange(e.target.value);
          setOpen(true);
          setActive(-1);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") setActive((a) => Math.min(a + 1, suggestions.length - 1));
          if (e.key === "ArrowUp") setActive((a) => Math.max(a - 1, -1));
          if (e.key === "Escape") setOpen(false);
        }}
      />
      {open && suggestions.length > 0 && (
        <ul className="suggestions" id={listId} role="listbox">
          {suggestions.map((s, i) => (
            <li key={s.name} role="option" aria-selected={i === active}>
              <button type="button" className={i === active ? "active" : ""} onMouseDown={() => pick(s)}>
                {s.name}
              </button>
            </li>
          ))}
        </ul>
      )}
    </form>
  );
}
