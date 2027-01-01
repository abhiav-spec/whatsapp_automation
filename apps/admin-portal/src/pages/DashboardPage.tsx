import { errorText, type Schemas } from "@whatsapp/api-client";
import { CampaignStatusBadge, ReportTotals, useDashboard } from "@whatsapp/features";
import { Card, EmptyState, ErrorMessage, Loading, PageHeader, Select, Table, buttonLook, type Column } from "@whatsapp/ui";
import { useState } from "react";
import { Link } from "react-router";

const PERIODS = [
  [1, "Today"],
  [7, "Last 7 days"],
  [30, "Last 30 days"],
  [90, "Last 90 days"],
] as const;
const number = new Intl.NumberFormat("en-IN");
const linkLook = "font-semibold text-brand hover:text-brand-dark";

type Recent = Schemas["RecentCampaignDto"];
const COLUMNS: Column<Recent>[] = [
  { title: "Campaign", cell: (row) => row.name },
  { title: "Status", cell: (row) => <CampaignStatusBadge status={row.status} /> },
  { title: "Created by", cell: (row) => row.created_by_name },
  { title: "Customers", cell: (row) => number.format(row.totals.customers), isNumber: true },
  { title: "Delivered", cell: (row) => number.format(row.totals.delivered), isNumber: true },
  { title: "Read", cell: (row) => number.format(row.totals.read), isNumber: true },
];

export function DashboardPage() {
  const [days, setDays] = useState(30);
  const { data, error } = useDashboard(days);
  return (
    <>
      <PageHeader title="Dashboard" text="All campaigns of all staff.">
        <Select label="Period" options={PERIODS} value={days} onChange={(e) => setDays(Number(e.target.value))} />
        <Link to="/campaigns" className={buttonLook("main")}>
          Campaigns
        </Link>
      </PageHeader>
      {error && <ErrorMessage>{errorText(error)}</ErrorMessage>}
      {data ? <Numbers data={data} /> : !error && <Loading />}
    </>
  );
}

function Numbers({ data }: { data: Schemas["DashboardDto"] }) {
  const { customers } = data;
  const groups = [
    ["All customers", customers.total],
    ["Agreed to offers", customers.with_consent],
    ["Said STOP", customers.opted_out],
    ["Not asked yet", customers.total - customers.with_consent - customers.opted_out],
  ] as const;
  return (
    <>
      {data.sending_paused && (
        <ErrorMessage>
          <strong>All sending is stopped.</strong> Look at the <Link to="/alerts" className="underline">alerts</Link> to see why.
        </ErrorMessage>
      )}
      <div className="grid items-start gap-6 xl:grid-cols-[5fr_3fr]">
        <Card title="Messages">
          <p className="text-quiet">Messages we sent in this time. Test messages are not counted.</p>
          <ReportTotals totals={data.messages} outOf={data.messages.sent} />
        </Card>
        <NeedsAttention data={data} />
      </div>
      <Card title="Customers" action={<Link to="/customers" className={linkLook}>See all</Link>}>
        <dl className="grid grid-cols-2 gap-5 sm:grid-cols-4">
          {groups.map(([name, count]) => (
            <div key={name} className="flex flex-col-reverse gap-0.5">
              <dt className="text-quiet">{name}</dt>
              <dd className="text-[26px] leading-tight font-semibold tabular-nums">{number.format(count)}</dd>
            </div>
          ))}
        </dl>
      </Card>
      <Card title="Newest campaigns" action={<Link to="/campaigns" className={linkLook}>See all</Link>}>
        {data.recent_campaigns.length ? (
          <Table label="Newest campaigns" columns={COLUMNS} rows={data.recent_campaigns} rowKey={(row) => row.id} />
        ) : (
          <EmptyState title="There is no campaign yet." />
        )}
      </Card>
    </>
  );
}

function NeedsAttention({ data }: { data: Schemas["DashboardDto"] }) {
  const work = [
    { count: data.campaigns.pending_approval ?? 0, one: "Campaign to approve", many: "Campaigns to approve", text: "Staff wait for your answer", to: "/approvals" },
    { count: data.open_follow_ups, one: "Open follow-up", many: "Open follow-ups", text: "Customers who need a call", to: "/follow-ups" },
    { count: data.open_alerts ?? 0, one: "Open alert", many: "Open alerts", text: "Problems to look at", to: "/alerts" },
  ].filter(({ count }) => count > 0);
  return (
    <Card title="Needs your attention">
      {work.length === 0 && <p className="text-quiet">Nothing at the moment.</p>}
      <ul className="-mx-3 flex flex-col gap-1">
        {work.map(({ count, one, many, text, to }) => (
          <li key={to}>
            <Link to={to} className="flex items-center gap-3.5 rounded-lg p-3 hover:bg-head">
              <span className="min-w-8 text-center text-[22px] font-semibold tabular-nums">{count}</span>
              <span className="flex flex-col">
                <span className="font-semibold">{count === 1 ? one : many}</span>
                <span className="text-quiet">{text}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}
