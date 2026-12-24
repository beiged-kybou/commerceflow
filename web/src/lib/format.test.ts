/** Text formatting. */
import { expect, test } from "vitest";

import { countOf, formatMoney, toLabel } from "./format";

test("money shows the taka sign and other currencies by code", () => {
  expect(formatMoney("1450.00")).toBe("৳1,450");
  expect(formatMoney(12, "USD")).toBe("USD 12");
});

test("codes become readable labels", () => {
  expect(toLabel("unknown_product")).toBe("Unknown product");
  expect(toLabel("whatsapp")).toBe("WhatsApp");
});

test("counts agree with their noun", () => {
  expect(countOf(1, "order")).toBe("1 order");
  expect(countOf(1200, "order")).toBe("1,200 orders");
});
