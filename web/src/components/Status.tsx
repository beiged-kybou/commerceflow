/** A state shown as a coloured dot with its name, so colour never stands alone. */

import { toLabel } from "../lib/format";

const TONES: Record<string, "good" | "warn" | "bad" | "accent"> = {
  delivered: "good",
  won: "good",
  done: "good",
  handled: "good",
  processed: "good",
  committed: "good",
  confirmed: "accent",
  processing: "accent",
  shipped: "accent",
  qualified: "accent",
  running: "accent",
  pending: "warn",
  open: "warn",
  previewed: "warn",
  returned: "warn",
  quarantined: "bad",
  cancelled: "bad",
  lost: "bad",
};

export function Status({ value }: { value: string }) {
  return (
    <span className="status" data-tone={TONES[value] ?? "quiet"}>
      {toLabel(value)}
    </span>
  );
}
