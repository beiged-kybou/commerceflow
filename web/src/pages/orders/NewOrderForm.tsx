/** Records an order that a customer confirmed by phone, in person or in a chat. */

import { useState } from "react";

import { type FieldSpec, type FormValues, RecordForm } from "../../components/RecordForm";
import { send } from "../../lib/api";
import { formatMoney } from "../../lib/format";
import { useChange, usePage } from "../../lib/hooks";
import type { Customer, Order, Product } from "../../lib/types";

const CHOICES = { limit: 100 };

export function NewOrderForm({ onDone }: { onDone: () => void }) {
  const customers = usePage<Customer>("/customers", CHOICES).data?.items;
  const products = usePage<Product>("/products", CHOICES).data?.items;
  // One key per opened form: pressing the button twice cannot create two orders.
  const [requestKey] = useState(() => crypto.randomUUID());

  const create = useChange(
    ({ customer_id, sku, quantity, shipping }: FormValues) =>
      send<Order>(
        "POST",
        "/orders",
        {
          customer_id,
          shipping: shipping ?? "0",
          ordered_at: new Date().toISOString(),
          items: [{ sku, quantity: Number(quantity), unit_price: products!.find((p) => p.sku === sku)!.unit_price }],
        },
        { "Idempotency-Key": requestKey },
      ),
    (order) => {
      onDone();
      return `Draft order for ${order.customer.name} added`;
    },
  );

  if (!customers || !products) return null;
  const fields: FieldSpec[] = [
    { name: "customer_id", label: "Customer", options: customers.map((c) => ({ value: c.id, label: c.name })) },
    {
      name: "sku",
      label: "Product",
      options: products
        .filter((product) => product.is_active)
        .map((p) => ({ value: p.sku, label: `${p.name}, ${formatMoney(p.unit_price, p.currency)}` })),
    },
    { name: "quantity", label: "Quantity", type: "number", initial: "1" },
    { name: "shipping", label: "Shipping in taka", type: "number", initial: "60", optional: true },
  ];
  return <RecordForm fields={fields} submitLabel="Add order" busy={create.isPending} onSubmit={(values) => create.mutate(values)} />;
}
