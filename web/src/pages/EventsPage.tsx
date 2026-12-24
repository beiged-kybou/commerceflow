/** What connected shops and social channels sent, for administrators. */

import { useState } from "react";

import { Choice } from "../components/Choice";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import { Status } from "../components/Status";
import { send } from "../lib/api";
import { countOf, formatTime, toLabel } from "../lib/format";
import { useChange } from "../lib/hooks";
import type { InboundEvent, Scenario } from "../lib/types";

const FILTERS = [
  { value: "", label: "All" },
  { value: "pending", label: "Pending" },
  { value: "quarantined", label: "Quarantined" },
  { value: "processed", label: "Processed" },
];

const SCENARIOS: { value: Scenario; label: string }[] = [
  { value: "new_order", label: "Send a test order" },
  { value: "duplicate_delivery", label: "Send one order five times" },
  { value: "unknown_product", label: "Send an unknown product" },
  { value: "new_message", label: "Send a message" },
];

const COLUMNS: Column<InboundEvent>[] = [
  { header: "Event", cell: (event) => event.external_event_id },
  { header: "Sender", cell: (event) => toLabel(event.provider), minor: true },
  { header: "Received", cell: (event) => formatTime(event.created_at), minor: true },
  { header: "Status", cell: (event) => <Status value={event.status} /> },
  { header: "Repeats ignored", cell: (event) => event.duplicate_count, numeric: true },
];

function EventDetail({ event }: { event: InboundEvent }) {
  const replay = useChange(
    () => send<InboundEvent>("POST", `/events/${event.id}/replay`),
    () => "Event sent for another try",
  );
  return (
    <>
      <p>
        {event.error_message ?? "No problems."} {countOf(event.attempts, "attempt")} so far.
      </p>
      {event.status === "quarantined" && (
        <div className="actions">
          <button type="button" className="primary" disabled={replay.isPending} onClick={() => replay.mutate(undefined)}>
            Try again
          </button>
        </div>
      )}
    </>
  );
}

function ScenarioButtons() {
  const simulate = useChange(
    (scenario: Scenario) => send<{ events_sent: number }>("POST", "/events/simulate", { scenario }),
    ({ events_sent }) => `${countOf(events_sent, "test event")} sent`,
  );
  return (
    <div className="actions">
      {SCENARIOS.map(({ value, label }) => (
        <button key={value} type="button" className="secondary" disabled={simulate.isPending} onClick={() => simulate.mutate(value)}>
          {label}
        </button>
      ))}
    </div>
  );
}

export function EventsPage() {
  const [status, setStatus] = useState("");
  return (
    <ListPage
      title="Events"
      path="/events"
      query={{ status }}
      columns={COLUMNS}
      detail={(event) => <EventDetail event={event} />}
      filters={
        <>
          <Choice label="Status" options={FILTERS} value={status} onChange={setStatus} />
          <ScenarioButtons />
        </>
      }
      empty="No events yet. Send a test order to see one arrive."
    />
  );
}
