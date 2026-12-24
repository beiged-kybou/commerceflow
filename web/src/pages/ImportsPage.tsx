/** Brings in files. Nothing changes until the preview is committed. */

import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import { type FieldSpec, RecordForm } from "../components/RecordForm";
import { Status } from "../components/Status";
import { download, send } from "../lib/api";
import { countOf, formatTime, toLabel } from "../lib/format";
import { useChange } from "../lib/hooks";
import type { ImportJob } from "../lib/types";

const ERRORS_SHOWN = 5;

const COLUMNS: Column<ImportJob>[] = [
  { header: "File", cell: (job) => job.filename },
  { header: "Contains", cell: (job) => toLabel(job.kind), minor: true },
  { header: "Uploaded", cell: (job) => formatTime(job.created_at), minor: true },
  { header: "Status", cell: (job) => <Status value={job.status} /> },
  { header: "Rejected", cell: (job) => job.rejected_count, numeric: true },
];

const FIELDS: FieldSpec[] = [
  {
    name: "kind",
    label: "What is in the file?",
    options: ["orders", "products", "customers", "stock"].map((value) => ({ value, label: toLabel(value) })),
  },
  { name: "file", label: "File", type: "file", hint: "CSV or Excel. Templates are in the data folder." },
];

function UploadForm({ onDone }: { onDone: () => void }) {
  const upload = useChange(
    (form: FormData) => send<ImportJob>("POST", "/imports", form),
    (job) => {
      onDone();
      return `Checked ${countOf(job.row_count, "row")}. Open the file in the list to commit it.`;
    },
  );
  return (
    <RecordForm fields={FIELDS} submitLabel="Check file" busy={upload.isPending} onSubmit={(_, form) => upload.mutate(form)} />
  );
}

function ImportDetail({ job }: { job: ImportJob }) {
  const commit = useChange(
    () => send<ImportJob>("POST", `/imports/${job.id}/commit`),
    () => "Import committed",
  );
  const isWaiting = job.status === "previewed";
  return (
    <>
      <p>
        {isWaiting ? "This will add" : "This added"} {countOf(job.new_count, "record")} and update {job.update_count}.
      </p>
      {job.errors.length > 0 && (
        <ul className="problems">
          {job.errors.slice(0, ERRORS_SHOWN).map((error, index) => (
            <li key={index}>
              Row {error.row}: {error.field && `${error.field}. `}
              {error.message}
            </li>
          ))}
        </ul>
      )}
      <div className="actions">
        {isWaiting && (
          <button type="button" className="primary" disabled={commit.isPending} onClick={() => commit.mutate(undefined)}>
            Commit import
          </button>
        )}
        {job.errors.length > 0 && (
          <button type="button" className="secondary" onClick={() => download(`/imports/${job.id}/errors.csv`, "import-errors.csv")}>
            Download all problems
          </button>
        )}
      </div>
    </>
  );
}

export function ImportsPage() {
  return (
    <ListPage
      title="Imports"
      path="/imports"
      columns={COLUMNS}
      detail={(job) => <ImportDetail job={job} />}
      add={{ label: "Import a file", form: (close) => <UploadForm onDone={close} /> }}
      empty="No files yet. Import orders, products, customers or a stock count from a spreadsheet."
    />
  );
}
