/** Follow-ups with deadlines. */

import { useState } from "react";

import { Choice } from "../components/Choice";
import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import type { FieldSpec } from "../components/RecordForm";
import { send } from "../lib/api";
import { formatTime } from "../lib/format";
import { useChange } from "../lib/hooks";
import type { Task } from "../lib/types";

const FILTERS = [
  { value: "open", label: "Open" },
  { value: "done", label: "Done" },
];

const FIELDS: FieldSpec[] = [
  { name: "title", label: "What needs doing?" },
  { name: "due_at", label: "Due", type: "datetime-local" },
];

function TaskCheckbox({ task }: { task: Task }) {
  const change = useChange(
    (status: Task["status"]) => send<Task>("POST", `/tasks/${task.id}/status`, { status }),
    (changed) => (changed.status === "done" ? "Task done" : "Task reopened"),
  );
  return (
    <label className="task-check">
      <input
        type="checkbox"
        checked={task.status === "done"}
        disabled={change.isPending}
        onChange={(event) => change.mutate(event.target.checked ? "done" : "open")}
      />
      {task.title}
    </label>
  );
}

function DueTime({ task }: { task: Task }) {
  const isLate = task.status === "open" && new Date(task.due_at) < new Date();
  return isLate ? (
    <span className="status" data-tone="bad">
      Overdue since {formatTime(task.due_at)}
    </span>
  ) : (
    formatTime(task.due_at)
  );
}

const COLUMNS: Column<Task>[] = [
  { header: "Task", cell: (task) => <TaskCheckbox task={task} /> },
  { header: "Due", cell: (task) => <DueTime task={task} />, numeric: true },
];

export function TasksPage() {
  const [status, setStatus] = useState("open");
  return (
    <ListPage
      title="Tasks"
      path="/tasks"
      query={{ status }}
      columns={COLUMNS}
      filters={<Choice label="Status" options={FILTERS} value={status} onChange={setStatus} />}
      add={{
        label: "Add task",
        form: (close) => (
          <CreateForm
            path="/tasks"
            fields={FIELDS}
            submitLabel="Add task"
            done="Task added"
            onDone={close}
            prepare={(values) => ({ ...values, due_at: new Date(values.due_at!).toISOString() })}
          />
        ),
      }}
      empty={status === "open" ? "Nothing left to do." : "No finished tasks yet."}
    />
  );
}
