import type { Schemas } from "@whatsapp/api-client";
import { EmptyState, Table, showNumber } from "@whatsapp/ui";
import { SKIPPED_BECAUSE } from "../campaigns/campaignTexts";

/** Why some customers did not get the message. */
export function FailureReasons({ report }: { report: Schemas["CampaignReportDto"] }) {
  const rows: [reason: string, count: number][] = [
    ...report.failures.map(({ reason, count }) => [reason, count] as [string, number]),
    ...Object.entries(report.skipped_because).map(([name, count]) => [`Skipped: ${SKIPPED_BECAUSE[name] ?? name}`, count] as [string, number]),
  ];
  if (report.totals.unknown) rows.push(["No clear answer from Meta. Not sent again", report.totals.unknown]);
  if (!rows.length) return <EmptyState title="There were no problems." />;
  return (
    <Table
      label="Problems"
      isNarrow
      rows={rows}
      rowKey={([reason]) => reason}
      columns={[
        { title: "Why not sent or not delivered", cell: ([reason]) => <span className="font-normal">{reason}</span> },
        { title: "Customers", cell: ([, count]) => showNumber(count), isNumber: true },
      ]}
    />
  );
}
