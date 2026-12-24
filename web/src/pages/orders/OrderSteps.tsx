/** The way of an order from confirmed to delivered. */

import { Status } from "../../components/Status";
import { toLabel } from "../../lib/format";
import type { OrderStatus } from "../../lib/types";

const STEPS: OrderStatus[] = ["confirmed", "processing", "shipped", "delivered"];

export function OrderSteps({ status }: { status: OrderStatus }) {
  const reached = STEPS.indexOf(status);
  // Drafts, cancelled and returned orders are not on the way.
  if (reached < 0) return <Status value={status} />;
  return (
    <ol className="steps">
      {STEPS.map((step, index) => (
        <li key={step} data-reached={index <= reached} aria-current={index === reached ? "step" : undefined}>
          {toLabel(step)}
        </li>
      ))}
    </ol>
  );
}
