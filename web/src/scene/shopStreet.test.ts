/** The pile of parcels. */
import { expect, test } from "vitest";

import { MAX_PARCELS, stackParcels } from "./shopStreet";

test("shows one parcel per order up to the limit", () => {
  expect(stackParcels(0)).toHaveLength(0);
  expect(stackParcels(7)).toHaveLength(7);
  expect(stackParcels(500)).toHaveLength(MAX_PARCELS);
  expect(stackParcels(500, 3)).toHaveLength(6);
});

test("each row is shorter than the one below it", () => {
  const rows = stackParcels(10).map((parcel) => parcel.row);
  expect(rows).toEqual([0, 0, 0, 0, 1, 1, 1, 2, 2, 3]);
});
