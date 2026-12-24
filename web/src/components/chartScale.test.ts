/** Chart arithmetic. */
import { expect, test } from "vitest";

import { linePath, niceTicks, spreadPositions } from "./chartScale";

test("ticks are round and cover the largest value", () => {
  expect(niceTicks(870)).toEqual([0, 250, 500, 750, 1000]);
  expect(niceTicks(0)).toEqual([0, 1]);
});

test("label positions are evenly spread", () => {
  expect(spreadPositions(30, 5)).toEqual([0, 6, 12, 18, 24]);
  expect(spreadPositions(3, 5)).toEqual([0, 1, 2]);
});

test("a missing value leaves a gap in the line", () => {
  expect(linePath([{ x: 0, y: 1 }, null, { x: 2, y: 3 }])).toBe("M0.0 1.0M2.0 3.0");
});
