import type { ReactNode } from "react";

export type Column<Row> = {
  title: string;
  cell: (row: Row) => ReactNode;
  isNumber?: boolean;
};
type Props<Row> = { columns: Column<Row>[]; rows: Row[]; rowKey: (row: Row) => string; label: string; isNarrow?: boolean };

/** The first column names the row. On a phone the table scrolls sideways. */
export function Table<Row>({ columns, rows, rowKey, label, isNarrow }: Props<Row>) {
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-white" tabIndex={0} role="region" aria-label={label}>
      <table className={`w-full border-collapse text-left ${isNarrow ? "" : "min-w-3xl"}`}>
        <thead className="bg-head text-sm text-quiet">
          <tr>
            {columns.map(({ title, isNumber }) => (
              <th key={title} scope="col" className={`px-4 py-3 font-semibold ${isNumber ? "text-right" : ""}`}>
                {title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map(({ title, cell, isNumber }, place) => {
                const look = `px-4 py-3.5 ${isNumber ? "text-right tabular-nums" : ""}`;
                return place === 0 ? (
                  <th key={title} scope="row" className={`${look} font-semibold`}>
                    {cell(row)}
                  </th>
                ) : (
                  <td key={title} className={look}>
                    {cell(row)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
