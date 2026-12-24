/** The first page: how sales are going and what needs doing. */

import { useState } from "react";
import { Link } from "react-router";

import { BarList } from "../components/BarList";
import { Choice } from "../components/Choice";
import { LineChart } from "../components/LineChart";
import { download, type Query, withQuery } from "../lib/api";
import { countOf, formatCompact, formatDay, formatMoney, formatPercent, toLabel } from "../lib/format";
import { useOne } from "../lib/hooks";
import type { Summary } from "../lib/types";
import { ShopScene } from "../scene/ShopScene";

const PERIODS = [
  { value: "7", label: "7 days" },
  { value: "30", label: "30 days" },
  { value: "90", label: "90 days" },
];
const DAY_MS = 86_400_000;

/** Returns the first day of a period that ends today, as the API expects it. */
function periodQuery(days: string): Query {
  const start = new Date(Date.now() - (Number(days) - 1) * DAY_MS);
  return { start: start.toLocaleDateString("en-CA", { timeZone: "Asia/Dhaka" }) };
}

/** The sales result as one sentence. */
function Headline({ summary, days }: { summary: Summary; days: string }) {
  const { totals, cash_and_delivery: cash } = summary;
  return (
    <>
      <h1 className="headline">
        {countOf(totals.orders, "order")} brought in {formatMoney(totals.net_sales)} over the last {days} days.
      </h1>
      <p className="lead">
        The average order was {formatMoney(totals.average_order_value)}, and{" "}
        {formatPercent(totals.repeat_customer_rate)} of buyers ordered more than once. {formatMoney(cash.received)} came in
        and {formatMoney(cash.due)} is still due.
        {cash.on_time_rate !== null && ` ${formatPercent(cash.on_time_rate)} of parcels arrived on time.`}
      </p>
    </>
  );
}

/** Work that is waiting, each item linking to where it gets done. */
function OpenWork({ work }: { work: Summary["open_work"] }) {
  const items = [
    { to: "/orders", count: work.orders_to_ship, text: `${countOf(work.orders_to_ship, "order")} to ship` },
    { to: "/orders?late", count: work.late_deliveries, text: `${countOf(work.late_deliveries, "order")} late` },
    { to: "/inbox", count: work.open_conversations, text: `${countOf(work.open_conversations, "question")} to answer` },
    { to: "/products?low", count: work.low_stock_products, text: `${countOf(work.low_stock_products, "product")} running out` },
    { to: "/tasks", count: work.overdue_tasks, text: `${countOf(work.overdue_tasks, "task")} overdue` },
    { to: "/events", count: work.quarantined_events, text: `${countOf(work.quarantined_events, "event")} to fix` },
  ].filter((item) => item.count > 0);
  if (items.length === 0) return <p className="open-work">Nothing is waiting. All caught up.</p>;
  return (
    <ul className="open-work">
      {items.map((item) => (
        <li key={item.to}>
          <Link to={item.to}>{item.text}</Link>
        </li>
      ))}
    </ul>
  );
}

export function OverviewPage() {
  const [days, setDays] = useState("30");
  const query = periodQuery(days);
  const { data, error, isPlaceholderData } = useOne<Summary>("/reports/summary", query);
  if (error) return <p className="empty">{error.message}</p>;
  if (!data) return null;

  return (
    <div className="refreshable" data-stale={isPlaceholderData}>
      <div className="filters">
        <Choice label="Period" options={PERIODS} value={days} onChange={setDays} />
        <button
          type="button"
          className="quiet"
          onClick={() => download(withQuery("/reports/summary.xlsx", query), "commerceflow-summary.xlsx")}
        >
          Download for Excel
        </button>
      </div>
      <Headline summary={data} days={days} />
      <ShopScene ordersToShip={data.open_work.orders_to_ship} />
      <OpenWork work={data.open_work} />
      <LineChart
        title="Net sales per day"
        labels={data.daily.map((day) => formatDay(day.day))}
        series={[{ name: "net sales", values: data.daily.map((day) => Number(day.net_sales)), tone: 1 }]}
        formatValue={formatMoney}
        formatTick={formatCompact}
      />
      <BarList
        title="Net sales by channel"
        bars={data.channels.map((channel) => ({
          name: toLabel(channel.channel),
          value: Number(channel.net_sales),
          note: countOf(channel.orders, "order"),
        }))}
        formatValue={formatMoney}
      />
    </div>
  );
}
