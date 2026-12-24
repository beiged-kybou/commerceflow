/** Possible sales and how far each has come. */

import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import type { FieldSpec } from "../components/RecordForm";
import { Status } from "../components/Status";
import { send } from "../lib/api";
import { formatMoney, toLabel } from "../lib/format";
import { useChange, usePage } from "../lib/hooks";
import type { Activation, Lead, LeadStage } from "../lib/types";

const STAGES: LeadStage[] = ["new", "contacted", "qualified", "won", "lost"];
const SOURCES = ["website", "facebook", "instagram", "whatsapp", "phone", "event"];

const COLUMNS: Column<Lead>[] = [
  { header: "Lead", cell: (lead) => lead.title },
  { header: "Source", cell: (lead) => toLabel(lead.source), minor: true },
  { header: "Stage", cell: (lead) => <Status value={lead.stage} /> },
  { header: "Value", cell: (lead) => formatMoney(lead.estimated_value, lead.currency), numeric: true },
];

const FIELDS: FieldSpec[] = [
  { name: "title", label: "What do they want?" },
  { name: "source", label: "Source", options: SOURCES.map((value) => ({ value, label: toLabel(value) })) },
  { name: "estimated_value", label: "Estimated value in taka", type: "number", optional: true },
];

/** The form with the activations that a lead can be credited to. */
function NewLeadForm({ onDone }: { onDone: () => void }) {
  const activations = usePage<Activation>("/activations", { limit: 100 }).data?.items;
  if (!activations) return null;
  const options = activations.map(({ id, name }) => ({ value: id, label: name }));
  const credit: FieldSpec = {
    name: "activation_id",
    label: "Came from",
    options: [{ value: "", label: "No activation" }, ...options],
    optional: true,
  };
  return <CreateForm path="/leads" fields={[...FIELDS, credit]} submitLabel="Add lead" done="Lead added" onDone={onDone} />;
}

function StageButtons({ lead }: { lead: Lead }) {
  const move = useChange(
    (stage: LeadStage) => send<Lead>("PATCH", `/leads/${lead.id}`, { stage }),
    (moved) => `Lead moved to ${moved.stage}`,
  );
  return (
    <div className="actions">
      {STAGES.filter((stage) => stage !== lead.stage).map((stage) => (
        <button key={stage} type="button" className="secondary" disabled={move.isPending} onClick={() => move.mutate(stage)}>
          Move to {stage}
        </button>
      ))}
    </div>
  );
}

export function LeadsPage() {
  return (
    <ListPage
      title="Leads"
      path="/leads"
      columns={COLUMNS}
      detail={(lead) => <StageButtons lead={lead} />}
      add={{
        label: "Add lead",
        form: (close) => <NewLeadForm onDone={close} />,
      }}
      empty="No leads yet. Add the next person who shows interest."
    />
  );
}
