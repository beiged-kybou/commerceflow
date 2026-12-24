/** Orders from every channel, with their goods, money and parcel. */

import { useState } from "react";
import { useSearchParams } from "react-router";

import { Choice } from "../../components/Choice";
import type { Column } from "../../components/DataTable";
import { ListPage } from "../../components/ListPage";
import { Status } from "../../components/Status";
import { send } from "../../lib/api";
import { formatMoney, formatTime, toLabel } from "../../lib/format";
import { useChange } from "../../lib/hooks";
import type { Order, OrderStatus } from "../../lib/types";
import { DeliveryPanel } from "./DeliveryPanel";
import { NewOrderForm } from "./NewOrderForm";
import { OrderSteps } from "./OrderSteps";
import { PaymentPanel } from "./PaymentPanel";

type Shown = OrderStatus | "late" | "";

const FILTERS: { value: Shown; label: string }[] = [
  { value: "", label: "All" },
  { value: "draft", label: "Drafts" },
  { value: "confirmed", label: "Confirmed" },
  { value: "processing", label: "Processing" },
  { value: "shipped", label: "Shipped" },
  { value: "delivered", label: "Delivered" },
  { value: "late", label: "Late" },
];

const COLUMNS: Column<Order>[] = [
  { header: "Customer", cell: (order) => order.customer.name },
  { header: "Channel", cell: (order) => toLabel(order.source), minor: true },
  { header: "Ordered", cell: (order) => formatTime(order.ordered_at), minor: true },
  { header: "Status", cell: (order) => <Status value={order.status} /> },
  { header: "Total", cell: (order) => formatMoney(order.grand_total, order.currency), numeric: true },
];

/** The words on the button that moves an order to a status. */
const ACTIONS: Partial<Record<OrderStatus, string>> = {
  confirmed: "Confirm order",
  processing: "Start processing",
  shipped: "Mark as shipped",
  delivered: "Mark as delivered",
  returned: "Mark as returned",
  cancelled: "Cancel order",
};

/** Steps back, shown quietly after the step forward. */
const UNDOING: OrderStatus[] = ["cancelled", "returned"];

function OrderDetail({ order }: { order: Order }) {
  const move = useChange(
    (status: OrderStatus) => send<Order>("POST", `/orders/${order.id}/status`, { status }),
    (moved) => `Order is now ${moved.status}`,
  );
  return (
    <>
      <OrderSteps status={order.status} />
      <div className="actions">
        {order.next_statuses.map((status) => (
          <button
            key={status}
            type="button"
            className={UNDOING.includes(status) ? "quiet" : "primary"}
            disabled={move.isPending}
            onClick={() => move.mutate(status)}
          >
            {ACTIONS[status]}
          </button>
        ))}
      </div>
      <div className="panels">
        <section>
          <h3>Goods</h3>
          <ul className="order-lines">
        {order.items.map((item) => (
          <li key={item.sku}>
            <span>
              {item.quantity} × {item.product_name}
            </span>
            <span>{formatMoney(item.line_total, order.currency)}</span>
          </li>
        ))}
        <li>
          <span>Shipping</span>
          <span>{formatMoney(order.shipping, order.currency)}</span>
        </li>
      </ul>
        </section>
        <PaymentPanel order={order} />
        <DeliveryPanel order={order} />
      </div>
      <p className="fine-print">
        Reference {order.external_order_id}. Customer matched by {order.customer_match_reason.replaceAll("_", " ")}.
      </p>
    </>
  );
}

export function OrdersPage() {
  const [params] = useSearchParams();
  const [shown, setShown] = useState<Shown>(params.has("late") ? "late" : "");
  return (
    <ListPage
      title="Orders"
      path="/orders"
      query={shown === "late" ? { late: "true" } : { status: shown }}
      columns={COLUMNS}
      detail={(order) => <OrderDetail key={order.status} order={order} />}
      filters={<Choice label="Status" options={FILTERS} value={shown} onChange={setShown} />}
      add={{ label: "Add order", form: (close) => <NewOrderForm onDone={close} /> }}
      empty={shown === "late" ? "Nothing is late." : "No orders here yet. Add one, or import a file."}
    />
  );
}
