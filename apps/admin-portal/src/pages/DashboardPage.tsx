import { errorText, type Schemas } from "@whatsapp/api-client";
import { CampaignStatusBadge, ReportTotals, TextLink, useDashboard } from "@whatsapp/features";
import { Card, EmptyState, ErrorMessage, Loading, Numbers, PageHeader, Select, Table, buttonLook, showNumber, type Column } from "@whatsapp/ui";
import { useState } from "react";
import { Link } from "react-router";

const PERIODS = [
  [1, "Today"],
  [7, "Last 7 days"],
  [30, "Last 30 days"],
  [90, "Last 90 days"],
] as const;

type Recent = Schemas["RecentCampaignDto"];
const COLUMNS: Column<Recent>[] = [
  { title: "Campaign", cell: (row) => <TextLink to={`/campaigns/${row.id}`}>{row.name}</TextLink> },
  { title: "Status", cell: (row) => <CampaignStatusBadge status={row.status} /> },
  { title: "Created by", cell: (row) => row.created_by_name },
  { title: "Customers", cell: (row) => showNumber(row.totals.customers), isNumber: true },
  { title: "Delivered", cell: (row) => showNumber(row.totals.delivered), isNumber: true },
  { title: "Read", cell: (row) => showNumber(row.totals.read), isNumber: true },
];

export function DashboardPage() {
  const [days, setDays] = useState(30);
  const { data, error } = useDashboard(days);
  return (
    <>
      <PageHeader title="Dashboard" text="All campaigns of all staff.">
        <Select label="Period" options={PERIODS} value={days} onChange={(e) => setDays(Number(e.target.value))} />
        <Link to="/campaigns/new" className={buttonLook("main")}>
          New campaign
        </Link>
      </PageHeader>
      {error && <ErrorMessage>{errorText(error)}</ErrorMessage>}
      {data ? <Overview data={data} /> : !error && <Loading />}
    </>
  );
}

function Overview({ data }: { data: Schemas["DashboardDto"] }) {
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
      <Card title="Customers" action={<TextLink to="/customers">See all</TextLink>}>
        <Numbers rows={groups.map(([name, count]) => [name, showNumber(count)])} />
      </Card>
      <Card title="Newest campaigns" action={<TextLink to="/campaigns">See all</TextLink>}>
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
