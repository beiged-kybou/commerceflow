/** Where the parcel of an order is, in one sentence, and the form to change it. */

import { type FieldSpec, RecordForm } from "../../components/RecordForm";
import { SheetButton } from "../../components/SheetButton";
import { send } from "../../lib/api";
import { formatDay } from "../../lib/format";
import { useChange } from "../../lib/hooks";
import type { Order } from "../../lib/types";

const CLOSED = ["delivered", "returned", "cancelled"];

/** The state of the parcel as a person would say it. */
function describe({ delivery, status }: Order): string {
  if (status === "cancelled") return "Nothing will be sent.";
  if (!delivery) return "No courier yet.";
  const courier = delivery.courier ? ` with ${delivery.courier}` : "";
  if (delivery.delivered_at) return `Arrived ${formatDay(delivery.delivered_at)}${courier}.`;
  if (delivery.shipped_at) return `Left ${formatDay(delivery.shipped_at)}${courier}.`;
  return delivery.courier ? `Waiting to leave${courier}.` : "No courier yet.";
}

function DeliveryForm({ order, onDone }: { order: Order; onDone: () => void }) {
  const save = useChange(
    (values: object) => send<Order>("PATCH", `/orders/${order.id}/delivery`, values),
    () => {
      onDone();
      return "Delivery saved";
    },
  );
  const { courier, tracking_reference, promised_on } = order.delivery ?? {};
  const fields: FieldSpec[] = [
    { name: "courier", label: "Courier", initial: courier ?? "", optional: true },
    { name: "tracking_reference", label: "Tracking code", initial: tracking_reference ?? "", optional: true },
    { name: "promised_on", label: "Promised for", type: "date", initial: promised_on ?? "", optional: true },
  ];
  return <RecordForm fields={fields} submitLabel="Save delivery" busy={save.isPending} onSubmit={(values) => save.mutate(values)} />;
}

export function DeliveryPanel({ order }: { order: Order }) {
  const { delivery, status } = order;
  const isClosed = CLOSED.includes(status);
  return (
    <section>
      <h3>Delivery</h3>
      <p>{describe(order)}</p>
      {delivery?.promised_on && !isClosed && (
        <p>
          <span className="status" data-tone={delivery.is_overdue ? "bad" : "accent"}>
            Promised for {formatDay(delivery.promised_on)}
            {delivery.is_overdue && ", late"}
          </span>
        </p>
      )}
      {delivery?.tracking_reference && <p className="fine-print">Tracking code {delivery.tracking_reference}</p>}
      {!isClosed && (
        <div className="actions">
          <SheetButton label="Edit delivery">{(close) => <DeliveryForm order={order} onDone={close} />}</SheetButton>
        </div>
      )}
    </section>
  );
}
