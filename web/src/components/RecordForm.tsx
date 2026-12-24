/** Builds a form from a list of fields, so that each page only names its fields. */

import type { FormEvent, ReactNode } from "react";

export interface FieldSpec {
  name: string;
  label: string;
  type?: "text" | "email" | "tel" | "password" | "number" | "count" | "date" | "datetime-local" | "file";
  options?: { value: string; label: string }[];
  hint?: string;
  optional?: boolean;
  initial?: string;
  autoComplete?: string;
}

/** The entered values; fields left empty are missing. */
export type FormValues = Record<string, string>;

interface Props {
  fields: FieldSpec[];
  submitLabel: string;
  busy: boolean;
  onSubmit: (values: FormValues, form: FormData) => void;
  children?: ReactNode;
}

/** Drops empty text and files, leaving the values worth sending. */
function readValues(form: FormData): FormValues {
  return Object.fromEntries(
    [...form].filter((entry): entry is [string, string] => typeof entry[1] === "string" && entry[1] !== ""),
  );
}

/** Smallest difference between two amounts of money or two counts. */
const STEPS: Partial<Record<NonNullable<FieldSpec["type"]>, string>> = { number: "0.01", count: "1" };

function Input({ field }: { field: FieldSpec }) {
  const shared = { name: field.name, required: !field.optional, defaultValue: field.initial };
  if (field.options) {
    return (
      <select {...shared}>
        {field.options.map(({ value, label }) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
    );
  }
  const step = field.type && STEPS[field.type];
  const type = step ? "number" : field.type;
  return <input {...shared} type={type ?? "text"} step={step} min={step && 0} autoComplete={field.autoComplete ?? "off"} />;
}

export function RecordForm({ fields, submitLabel, busy, onSubmit, children }: Props) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    onSubmit(readValues(form), form);
  }

  return (
    <form className="record-form" onSubmit={handleSubmit}>
      {fields.map((field) => (
        <label key={field.name} className="field">
          <span>
            {field.label}
            {field.optional && <small> optional</small>}
          </span>
          <Input field={field} />
          {field.hint && <small>{field.hint}</small>}
        </label>
      ))}
      {children}
      <button type="submit" className="primary" disabled={busy}>
        {submitLabel}
      </button>
    </form>
  );
}
