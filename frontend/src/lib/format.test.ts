import { describe, expect, it } from "vitest";
import { distanceKm, hhmm, isoDate, pct, secondsAgo } from "./format";

describe("format helpers", () => {
  it("formats percentages and times", () => {
    expect(pct(0.834)).toBe("83%");
    expect(hhmm("08:30:00")).toBe("08:30");
  });

  it("formats relative time", () => {
    const now = new Date("2026-12-08T10:00:30").getTime();
    expect(secondsAgo("2026-12-08T10:00:18", now)).toBe("12 s ago");
    expect(secondsAgo("2026-12-08T09:55:30", now)).toBe("5 min ago");
    expect(secondsAgo(null, now)).toBe("never");
  });

  it("uses the local calendar date", () => {
    expect(isoDate(new Date(2026, 0, 5, 23, 59))).toBe("2026-01-05");
  });

  it("computes great-circle distance", () => {
    // Palace of Culture -> Warsaw Chopin Airport is roughly 7.6 km
    expect(distanceKm([52.2318, 21.006], [52.17, 20.973])).toBeCloseTo(7.3, 0);
  });
});
