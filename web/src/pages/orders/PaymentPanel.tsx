/** What has been paid for an order, in one sentence, and the way to record more. */

import { useState } from "react";

import { type FieldSpec, RecordForm } from "../../components/RecordForm";
import { SheetButton } from "../../components/SheetButton";
import { send } from "../../lib/api";
import { formatDay, formatMoney, toLabel } from "../../lib/format";
import { useChange } from "../../lib/hooks";
import type { Order, PaymentKind, PaymentMethod } from "../../lib/types";

const METHODS: PaymentMethod[] = ["cash", "mobile_wallet", "card", "bank_transfer", "other"];

/** The state of the payments as a person would say it. */
function describe({ status, settlement, currency }: Order): string {
  const due = Number(settlement.due);
  const refundable = Number(settlement.refundable);
  if (status === "draft") return "Payments can be recorded once the order is confirmed.";
  if (due > 0) return `${formatMoney(due, currency)} is still due.`;
  if (settlement.status === "refunded") return "The money was given back.";
  if (status === "cancelled" || status === "returned") {
    return refundable > 0 ? `${formatMoney(refundable, currency)} should be given back.` : "Nothing was paid.";
  }
  return "Paid in full.";
}

interface FormProps {
  order: Order;
  kind: PaymentKind;
  onDone: () => void;
}

function PaymentForm({ order, kind, onDone }: FormProps) {
  // One key per opened form: pressing the button twice cannot record the money twice.
  const [requestKey] = useState(() => crypto.randomUUID());
  const save = useChange(
    (values: object) => send<Order>("POST", `/orders/${order.id}/payments`, { ...values, kind }, { "Idempotency-Key": requestKey }),
    () => {
      onDone();
      return kind === "payment" ? "Payment recorded" : "Refund recorded";
    },
  );
  const { due, refundable } = order.settlement;
  const fields: FieldSpec[] = [
    { name: "amount", label: "Amount in taka", type: "number", initial: kind === "payment" ? due : refundable },
    { name: "method", label: "Method", options: METHODS.map((value) => ({ value, label: toLabel(value) })) },
    { name: "reference", label: "Reference", optional: true, hint: "Such as the transaction number of a mobile wallet" },
  ];
  return <RecordForm fields={fields} submitLabel={LABELS[kind]} busy={save.isPending} onSubmit={(values) => save.mutate(values)} />;
}

const LABELS: Record<PaymentKind, string> = { payment: "Record payment", refund: "Record refund" };

export function PaymentPanel({ order }: { order: Order }) {
  const { settlement, payments, currency } = order;
  const kinds: PaymentKind[] = [];
  if (order.status !== "draft" && Number(settlement.due) > 0) kinds.push("payment");
  if (Number(settlement.refundable) > 0) kinds.push("refund");
  return (
    <section>
      <h3>Payment</h3>
      <p>{describe(order)}</p>
      <ul className="order-lines fine-print">
        {payments.map((payment) => (
          <li key={payment.id}>
            <span>
              {payment.kind === "refund" ? "Refund, " : ""}
              {toLabel(payment.method)}, {formatDay(payment.paid_at)}
            </span>
            <span>{formatMoney(payment.amount, currency)}</span>
          </li>
        ))}
      </ul>
      <div className="actions">
        {kinds.map((kind) => (
          <SheetButton key={kind} label={LABELS[kind]}>
            {(close) => <PaymentForm order={order} kind={kind} onDone={close} />}
          </SheetButton>
        ))}
      </div>
    </section>
  );
}
