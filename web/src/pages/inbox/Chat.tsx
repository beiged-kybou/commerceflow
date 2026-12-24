/** One conversation, and what staff can make of it. */

import { CreateForm } from "../../components/CreateForm";
import type { FieldSpec } from "../../components/RecordForm";
import { SheetButton } from "../../components/SheetButton";
import { send } from "../../lib/api";
import { formatTime, toLabel } from "../../lib/format";
import { useChange } from "../../lib/hooks";
import type { Conversation } from "../../lib/types";

/** Channels that also report what we answer in their own app. */
const SHOWS_REPLIES = ["facebook", "instagram"];

const LEAD_FIELDS: FieldSpec[] = [{ name: "title", label: "What do they want?" }];

function ChatActions({ conversation }: { conversation: Conversation }) {
  const { id, status, customer, lead_id, contact_name } = conversation;
  const next = status === "open" ? "handled" : "open";
  const mark = useChange(
    () => send<Conversation>("POST", `/conversations/${id}/status`, { status: next }),
    () => (next === "handled" ? "Marked as handled" : "Conversation reopened"),
  );
  const nameField: FieldSpec = { name: "name", label: "Name", initial: contact_name ?? "" };
  return (
    <div className="actions">
      <button type="button" className="primary" disabled={mark.isPending} onClick={() => mark.mutate(undefined)}>
        {next === "handled" ? "Mark as handled" : "Reopen"}
      </button>
      {!lead_id && (
        <SheetButton label="Create lead">
          {(close) => (
            <CreateForm path={`/conversations/${id}/lead`} fields={LEAD_FIELDS} submitLabel="Create lead" done="Lead created" onDone={close} />
          )}
        </SheetButton>
      )}
      {!customer && (
        <SheetButton label="Save as customer">
          {(close) => (
            <CreateForm
              path={`/conversations/${id}/customer`}
              fields={[nameField]}
              submitLabel="Save as customer"
              done="Customer saved"
              onDone={close}
            />
          )}
        </SheetButton>
      )}
    </div>
  );
}

interface Props {
  conversation: Conversation;
  onBack: () => void;
}

export function Chat({ conversation, onBack }: Props) {
  const { contact_name, channel, customer, lead_id, messages } = conversation;
  const facts = [customer ? `Customer: ${customer.name}.` : "Not a customer yet.", lead_id && "Already a lead."];
  return (
    <section className="chat" aria-label="Conversation">
      <button type="button" className="quiet back" onClick={onBack}>
        Back to all
      </button>
      <h2>
        {contact_name ?? "Unknown"} on {toLabel(channel)}
      </h2>
      <p className="fine-print">{facts.filter(Boolean).join(" ")}</p>
      <ol className="messages">
        {messages.map((message) => (
          <li key={message.id} data-direction={message.direction}>
            <p>{message.text}</p>
            <small>
              {message.direction === "outbound" && "You, "}
              {formatTime(message.sent_at)}
            </small>
          </li>
        ))}
      </ol>
      <ChatActions conversation={conversation} />
      <p className="fine-print">
        Answer in {toLabel(channel)} itself.{SHOWS_REPLIES.includes(channel) && " Your reply appears here."}
      </p>
    </section>
  );
}
