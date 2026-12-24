/** Campaigns, fairs and visits: when they run, what they cost and what they brought in. */

import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { DateStrip } from "../components/DateStrip";
import { ListPage } from "../components/ListPage";
import { type FieldSpec, RecordForm } from "../components/RecordForm";
import { SheetButton } from "../components/SheetButton";
import { Status } from "../components/Status";
import { send } from "../lib/api";
import { countOf, formatMoney, toLabel } from "../lib/format";
import { useChange } from "../lib/hooks";
import { MANAGERS, useHasRole } from "../lib/roles";
import type { Activation, ActivationStage } from "../lib/types";

const STAGES: ActivationStage[] = ["planned", "running", "done", "cancelled"];
const CHANNELS = ["facebook", "instagram", "whatsapp", "website", "phone", "event"];
const STRIP_TONES: Record<ActivationStage, string> = { planned: "quiet", running: "accent", done: "good", cancelled: "quiet" };

const COLUMNS: Column<Activation>[] = [
  { header: "Activation", cell: (activation) => activation.name },
  {
    header: "Days",
    cell: ({ starts_on, ends_on, stage }) => <DateStrip start={starts_on} end={ends_on} tone={STRIP_TONES[stage]} />,
    minor: true,
  },
  { header: "Stage", cell: (activation) => <Status value={activation.stage} /> },
  { header: "Leads", cell: (activation) => activation.leads, numeric: true },
];

const FIELDS: FieldSpec[] = [
  { name: "name", label: "Name" },
  { name: "channel", label: "Channel", options: CHANNELS.map((value) => ({ value, label: toLabel(value) })) },
  { name: "starts_on", label: "First day", type: "date" },
  { name: "ends_on", label: "Last day", type: "date" },
  { name: "budget", label: "Budget in taka", type: "number", optional: true },
];

function SpendingForm({ activation, onDone }: { activation: Activation; onDone: () => void }) {
  const save = useChange(
    (values: object) => send<Activation>("PATCH", `/activations/${activation.id}`, values),
    () => {
      onDone();
      return "Spending saved";
    },
  );
  const fields: FieldSpec[] = [
    { name: "spent", label: "Spent so far in taka", type: "number", initial: activation.spent },
    { name: "budget", label: "Budget in taka", type: "number", initial: activation.budget },
  ];
  return <RecordForm fields={fields} submitLabel="Save spending" busy={save.isPending} onSubmit={(values) => save.mutate(values)} />;
}

function ActivationDetail({ activation }: { activation: Activation }) {
  const mayEdit = useHasRole(MANAGERS);
  const move = useChange(
    (stage: ActivationStage) => send<Activation>("PATCH", `/activations/${activation.id}`, { stage }),
    (moved) => `${moved.name} is now ${moved.stage}`,
  );
  const { leads, won_leads, won_value, spent, budget, currency, open_tasks, channel } = activation;
  return (
    <>
      <p>
        {leads === 0
          ? `No leads from ${toLabel(channel)} yet.`
          : `${countOf(leads, "lead")} from ${toLabel(channel)}. ${won_leads} won, worth ${formatMoney(won_value, currency)}.`}{" "}
        {formatMoney(spent, currency)} spent of {formatMoney(budget, currency)}.
      </p>
      <p className="fine-print">
        {countOf(open_tasks, "open task")}. Leads count here because staff credited them, which does not prove the cause.
      </p>
      {mayEdit && (
        <div className="actions">
          {STAGES.filter((stage) => stage !== activation.stage).map((stage) => (
            <button key={stage} type="button" className="secondary" disabled={move.isPending} onClick={() => move.mutate(stage)}>
              Mark as {stage}
            </button>
          ))}
          <SheetButton label="Edit spending">{(close) => <SpendingForm activation={activation} onDone={close} />}</SheetButton>
        </div>
      )}
    </>
  );
}

export function ActivationsPage() {
  const mayPlan = useHasRole(MANAGERS);
  return (
    <ListPage
      title="Activations"
      path="/activations"
      columns={COLUMNS}
      detail={(activation) => <ActivationDetail activation={activation} />}
      add={
        mayPlan
          ? {
              label: "Plan activation",
              form: (close) => (
                <CreateForm path="/activations" fields={FIELDS} submitLabel="Plan activation" done="Activation planned" onDone={close} />
              ),
            }
          : undefined
      }
      empty="No activations yet. Plan a campaign, a fair or a round of visits."
    />
  );
}
