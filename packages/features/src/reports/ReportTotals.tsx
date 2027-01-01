import type { Schemas } from "@whatsapp/api-client";

const number = new Intl.NumberFormat("en-IN");

/** Sent, delivered and read as bars. Each one is a part of the one before. */
export function ReportTotals({ totals, outOf }: { totals: Schemas["TotalsDto"]; outOf: number }) {
  const bars = [
    ["Sent", totals.sent, "bg-deep"],
    ["Delivered", totals.delivered, "bg-brand"],
    ["Read", totals.read, "bg-[#5aa384]"],
  ] as const;
  return (
    <div className="flex flex-col gap-4">
      {bars.map(([name, count, color]) => {
        const share = outOf ? (count / outOf) * 100 : 0;
        return (
          <div key={name} className="flex flex-col gap-1.5">
            <div className="flex items-baseline gap-3">
              <span className="font-medium">{name}</span>
              <span className="ml-auto text-lg font-semibold tabular-nums">{number.format(count)}</span>
              <span className="min-w-12 text-right text-quiet tabular-nums">{Math.round(share)}%</span>
            </div>
            <div aria-hidden className="h-2.5 rounded-full bg-calm">
              <div className={`h-full rounded-full ${color}`} style={{ width: `${share}%` }} />
            </div>
          </div>
        );
      })}
      <dl className="flex flex-wrap gap-x-8 gap-y-2 border-t border-line pt-4">
        {(
          [
            ["Failed", totals.failed],
            ["No clear result", totals.unknown],
          ] as const
        ).map(([name, count]) => (
          <div key={name} className="flex gap-1.5">
            <dt className="text-quiet">{name}</dt>
            <dd className="font-semibold tabular-nums">{number.format(count)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
