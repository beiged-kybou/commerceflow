/** The shared frame of every list: heading, "add" sheet, filters, table, pages. */

import { type ReactNode, useState } from "react";

import type { Query } from "../lib/api";
import { usePage } from "../lib/hooks";
import { type Column, DataTable } from "./DataTable";
import { PAGE_SIZE, Pager } from "./Pager";
import { Sheet } from "./Sheet";

interface Props<Row> {
  title: string;
  path: string;
  query?: Query;
  columns: Column<Row>[];
  detail?: (row: Row) => ReactNode;
  empty: ReactNode;
  filters?: ReactNode;
  /** Label of the add button and the form shown in its sheet. */
  add?: { label: string; form: (close: () => void) => ReactNode };
}

export function ListPage<Row extends { id: string }>(props: Props<Row>) {
  const { title, path, query = {}, columns, detail, empty, filters, add } = props;
  const [adding, setAdding] = useState(false);
  const [position, setPosition] = useState({ filter: "", offset: 0 });
  // A changed filter starts again from the first page.
  const filter = JSON.stringify(query);
  const offset = position.filter === filter ? position.offset : 0;
  const { data, error, isPlaceholderData } = usePage<Row>(path, { ...query, limit: PAGE_SIZE, offset });

  return (
    <>
      <header className="page-head">
        <h1>{title}</h1>
        {add && (
          <button type="button" className="primary" onClick={() => setAdding(true)}>
            {add.label}
          </button>
        )}
      </header>
      {filters && <div className="filters">{filters}</div>}
      {error && <p className="empty">{error.message}</p>}
      <div className="refreshable" data-stale={isPlaceholderData}>
        {data && <DataTable caption={title} columns={columns} rows={data.items} detail={detail} empty={empty} />}
      </div>
      {data && (
        <Pager offset={offset} total={data.total} onMove={(next) => setPosition({ filter, offset: next })} />
      )}
      {add && (
        <Sheet title={add.label} open={adding} onClose={() => setAdding(false)}>
          {add.form(() => setAdding(false))}
        </Sheet>
      )}
    </>
  );
}
