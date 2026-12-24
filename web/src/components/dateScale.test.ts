/** Positions on the shared date line. */
import { expect, test } from "vitest";

import { placeOnStrip } from "./dateScale";

const NOW = new Date("2026-12-24T00:00:00Z");

test("a span that starts today begins at the mark for today", () => {
  const { left, width, today } = placeOnStrip("2026-12-24", "2026-12-29", NOW);
  expect(left).toBe(today);
  expect(width).toBeCloseTo(5);
});

test("days outside the line are cut off at its ends", () => {
  expect(placeOnStrip("2025-01-01", "2027-12-31", NOW)).toMatchObject({ left: 0, width: 100 });
});
