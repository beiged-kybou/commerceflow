/** Questions from social channels. On a phone, the list and the chat take turns. */

import { useState } from "react";

import { Choice } from "../../components/Choice";
import { PAGE_SIZE, Pager } from "../../components/Pager";
import { formatTime, toLabel } from "../../lib/format";
import { usePage } from "../../lib/hooks";
import type { Conversation } from "../../lib/types";
import { Chat } from "./Chat";

const FILTERS = [
  { value: "open", label: "Open" },
  { value: "handled", label: "Handled" },
  { value: "", label: "All" },
];

interface ItemProps {
  conversation: Conversation;
  isShown: boolean;
  onOpen: () => void;
}

function ConversationItem({ conversation, isShown, onOpen }: ItemProps) {
  const { contact_name, channel, last_message_at, messages } = conversation;
  return (
    <li>
      <button type="button" className="conversation" aria-pressed={isShown} onClick={onOpen}>
        <strong>{contact_name ?? "Unknown"}</strong>
        <small>{formatTime(last_message_at)}</small>
        <span className="snippet">{messages.at(-1)?.text}</span>
        <small>{toLabel(channel)}</small>
      </button>
    </li>
  );
}

export function InboxPage() {
  const [status, setStatus] = useState("open");
  const [offset, setOffset] = useState(0);
  const [openId, setOpenId] = useState<string | null>(null);
  const { data, error } = usePage<Conversation>("/conversations", { status, limit: PAGE_SIZE, offset });
  const chosen = data?.items.find((conversation) => conversation.id === openId);
  // Wide screens always show a chat; phones only the one that was tapped.
  const shown = chosen ?? data?.items[0];

  function showStatus(next: string) {
    setStatus(next);
    setOffset(0);
    setOpenId(null);
  }

  return (
    <>
      <header className="page-head">
        <h1>Inbox</h1>
        <Choice label="Status" options={FILTERS} value={status} onChange={showStatus} />
      </header>
      {error && <p className="empty">{error.message}</p>}
      {data && !shown && <p className="empty">{status === "open" ? "Everyone has an answer." : "No conversations here yet."}</p>}
      {shown && (
        <div className="inbox" data-chosen={chosen !== undefined}>
          <div className="conversations">
            <ul>
              {data!.items.map((conversation) => (
                <ConversationItem
                  key={conversation.id}
                  conversation={conversation}
                  isShown={conversation === shown}
                  onOpen={() => setOpenId(conversation.id)}
                />
              ))}
            </ul>
            <Pager offset={offset} total={data!.total} onMove={setOffset} />
          </div>
          <Chat key={shown.id} conversation={shown} onBack={() => setOpenId(null)} />
        </div>
      )}
    </>
  );
}
