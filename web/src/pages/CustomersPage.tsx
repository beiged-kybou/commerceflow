/** People and businesses that buy. */

import { useDeferredValue, useState } from "react";

import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import type { FieldSpec } from "../components/RecordForm";
import { formatDay } from "../lib/format";
import type { Customer } from "../lib/types";

const COLUMNS: Column<Customer>[] = [
  { header: "Name", cell: (customer) => customer.name },
  { header: "Email", cell: (customer) => customer.email ?? "None" },
  { header: "Phone", cell: (customer) => customer.phone ?? "None", minor: true },
  { header: "District", cell: (customer) => customer.district ?? "Unknown", minor: true },
  { header: "Added", cell: (customer) => formatDay(customer.created_at), minor: true, numeric: true },
];

const FIELDS: FieldSpec[] = [
  { name: "name", label: "Name" },
  { name: "email", label: "Email", type: "email", optional: true },
  { name: "phone", label: "Phone", type: "tel", optional: true, hint: "Such as 01712 345678" },
  { name: "district", label: "District", optional: true },
];

export function CustomersPage() {
  const [text, setText] = useState("");
  const search = useDeferredValue(text.trim());
  return (
    <ListPage
      title="Customers"
      path="/customers"
      query={{ search }}
      columns={COLUMNS}
      filters={
        <input
          type="search"
          aria-label="Search customers"
          placeholder="Search by name or email"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      }
      add={{
        label: "Add customer",
        form: (close) => (
          <CreateForm path="/customers" fields={FIELDS} submitLabel="Add customer" done="Customer added" onDone={close} />
        ),
      }}
      empty={search ? "Nobody matches that search." : "No customers yet. Add the first one."}
    />
  );
}
