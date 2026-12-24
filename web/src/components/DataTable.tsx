/** The one table used for every list. Rows can open to show more. */

import { Fragment, type ReactNode, useState } from "react";

export interface Column<Row> {
  header: string;
  cell: (row: Row) => ReactNode;
  /** Right-aligned digits for easy comparison. */
  numeric?: boolean;
  /** Hidden on narrow screens. */
  minor?: boolean;
}

interface Props<Row> {
  caption: string;
  columns: Column<Row>[];
  rows: Row[];
  /** Content revealed below a row when it is opened. */
  detail?: (row: Row) => ReactNode;
  empty: ReactNode;
}

const cellClass = <Row,>({ numeric, minor }: Column<Row>) =>
  [numeric && "numeric", minor && "minor"].filter(Boolean).join(" ");

export function DataTable<Row extends { id: string }>(props: Props<Row>) {
  const { caption, columns, rows, detail, empty } = props;
  const [openId, setOpenId] = useState<string | null>(null);
  if (rows.length === 0) return <div className="empty">{empty}</div>;

  return (
    <table className="data-table">
      <caption className="visually-hidden">{caption}</caption>
      <thead>
        <tr>
          {columns.map((column) => (
            <th key={column.header} scope="col" className={cellClass(column)}>
              {column.header}
            </th>
          ))}
          {detail && <th className="toggle-cell"><span className="visually-hidden">Details</span></th>}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <Fragment key={row.id}>
            <tr data-open={openId === row.id}>
              {columns.map((column) => (
                <td key={column.header} className={cellClass(column)}>
                  {column.cell(row)}
                </td>
              ))}
              {detail && (
                <td className="toggle-cell">
                  <button
                    type="button"
                    className="row-toggle"
                    aria-label="Show details"
                    aria-expanded={openId === row.id}
                    onClick={() => setOpenId(openId === row.id ? null : row.id)}
                  />
                </td>
              )}
            </tr>
            {detail && openId === row.id && (
              <tr className="detail-row">
                <td colSpan={columns.length + 1}>
                  <div className="detail">{detail(row)}</div>
                </td>
              </tr>
            )}
          </Fragment>
        ))}
      </tbody>
    </table>
  );
}
