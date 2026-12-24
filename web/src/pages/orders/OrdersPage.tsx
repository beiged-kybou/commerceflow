/** Orders from every channel, with their lines and next steps. */

import { useState } from "react";

import { Choice } from "../components/Choice";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import { Status } from "../components/Status";
import { send } from "../lib/api";
import { formatMoney, formatTime, toLabel } from "../lib/format";
import { useChange } from "../lib/hooks";
import type { Order, OrderStatus } from "../lib/types";
import { NewOrderForm } from "./NewOrderForm";

const FILTERS: { value: OrderStatus | ""; label: string }[] = [
  { value: "", label: "All" },
  { value: "draft", label: "Drafts" },
  { value: "confirmed", label: "Confirmed" },
  { value: "processing", label: "Processing" },
  { value: "shipped", label: "Shipped" },
  { value: "delivered", label: "Delivered" },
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

function OrderDetail({ order }: { order: Order }) {
  const move = useChange(
    (status: OrderStatus) => send<Order>("POST", `/orders/${order.id}/status`, { status }),
    (moved) => `Order is now ${moved.status}`,
  );
  return (
    <>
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
      <p className="fine-print">
        Reference {order.external_order_id}. Customer matched by {order.customer_match_reason.replaceAll("_", " ")}.
      </p>
      <div className="actions">
        {order.next_statuses.map((status) => (
          <button key={status} type="button" className="secondary" disabled={move.isPending} onClick={() => move.mutate(status)}>
            {ACTIONS[status]}
          </button>
        ))}
      </div>
    </>
  );
}

export function OrdersPage() {
  const [status, setStatus] = useState<OrderStatus | "">("");
  return (
    <ListPage
      title="Orders"
      path="/orders"
      query={{ status }}
      columns={COLUMNS}
      detail={(order) => <OrderDetail key={order.status} order={order} />}
      filters={<Choice label="Status" options={FILTERS} value={status} onChange={setStatus} />}
      add={{ label: "Add order", form: (close) => <NewOrderForm onDone={close} /> }}
      empty="No orders here yet. Add one, or import a file."
    />
  );
}
