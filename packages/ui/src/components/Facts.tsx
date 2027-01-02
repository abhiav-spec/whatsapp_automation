import type { ReactNode } from "react";

type Rows = readonly (readonly [name: string, value: ReactNode])[];

/** Names on the left, values on the right. */
export function Facts({ rows }: { rows: Rows }) {
  return (
    <dl className="flex flex-col divide-y divide-line">
      {rows.map(([name, value]) => (
        <div key={name} className="flex justify-between gap-4 py-2.5">
          <dt className="text-quiet">{name}</dt>
          <dd className="min-w-0 text-right font-medium break-words">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Big numbers with their names below. */
export function Numbers({ rows }: { rows: Rows }) {
  return (
    <dl className="grid grid-cols-[repeat(auto-fit,minmax(7rem,1fr))] gap-5">
      {rows.map(([name, value]) => (
        <div key={name} className="flex flex-col-reverse justify-end gap-0.5">
          <dt className="text-quiet">{name}</dt>
          <dd className="text-[26px] leading-tight font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
