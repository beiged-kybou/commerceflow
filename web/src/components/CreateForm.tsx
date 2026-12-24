/** A form that posts its values to one address, for records without special rules. */

import { send } from "../lib/api";
import { useChange } from "../lib/hooks";
import { type FieldSpec, type FormValues, RecordForm } from "./RecordForm";

interface Props {
  path: string;
  fields: FieldSpec[];
  submitLabel: string;
  /** Message shown when the record exists, such as "Customer added". */
  done: string;
  onDone: () => void;
  /** Adjusts the values before they are sent. */
  prepare?: (values: FormValues) => object;
}

export function CreateForm({ path, fields, submitLabel, done, onDone, prepare = (v) => v }: Props) {
  const create = useChange(
    (values: FormValues) => send("POST", path, prepare(values)),
    () => {
      onDone();
      return done;
    },
  );
  return <RecordForm fields={fields} submitLabel={submitLabel} busy={create.isPending} onSubmit={(values) => create.mutate(values)} />;
}
