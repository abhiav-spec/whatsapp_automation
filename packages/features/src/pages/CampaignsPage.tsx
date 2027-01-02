import { CAMPAIGN_STATUS_FILTER, CampaignStatusBadge, Loaded, SearchField, TextLink, useCampaigns, useFilters, useIsAdmin, useUsers, type CampaignRow } from "../index";
import { Card, EmptyState, PageHeader, Pagination, Select, Table, buttonLook, showMoney, showTime, type Column } from "@whatsapp/ui";
import { Link } from "react-router";

const COLUMNS: Column<CampaignRow>[] = [
  { title: "Campaign", cell: ({ id, name }) => <TextLink to={`/campaigns/${id}`}>{name}</TextLink> },
  { title: "Status", cell: ({ status }) => <CampaignStatusBadge status={status} /> },
  { title: "Template", cell: ({ template_name }) => template_name },
  { title: "Created by", cell: ({ created_by_name }) => created_by_name },
  { title: "Sending time", cell: ({ started_at, scheduled_at }) => showTime(started_at ?? scheduled_at) },
  { title: "Cost", cell: ({ estimated_cost }) => showMoney(estimated_cost), isNumber: true },
];

export function CampaignsPage() {
  const { filters, page, change } = useFilters("search", "status", "created_by");
  const campaigns = useCampaigns(filters, page);
  const { data: users = [] } = useUsers();
  const isAdmin = useIsAdmin();
  return (
    <>
      <PageHeader title="Campaigns" text={isAdmin ? "Campaigns of all staff, the newest first." : "Your campaigns, the newest first."}>
        <Link to="/campaigns/new" className={buttonLook("main")}>
          New campaign
        </Link>
      </PageHeader>
      <Card>
        <div className="flex flex-wrap items-end gap-4">
          <SearchField value={filters.search} placeholder="Name of the campaign" onSearch={(search) => change({ search })} />
          <Select label="Status" value={filters.status} onChange={(e) => change({ status: e.target.value })} options={CAMPAIGN_STATUS_FILTER} />
          {isAdmin && <Select label="Created by" value={filters.created_by} onChange={(e) => change({ created_by: e.target.value })} options={[["", "Everybody"], ...users.map(({ id, name }) => [id, name] as const)]} />}
        </div>
      </Card>
      <Loaded from={campaigns}>
        {(found) =>
          found.total ? (
            <>
              <Table label="Campaigns" columns={isAdmin ? COLUMNS : COLUMNS.filter(({ title }) => title !== "Created by")} rows={found.items} rowKey={({ id }) => id} />
              <Pagination {...found} onPage={(next) => change({ page: next })} />
            </>
          ) : (
            <EmptyState title={Object.values(filters).some(Boolean) ? "No campaign fits. Try another search." : "There is no campaign yet."} />
          )
        }
      </Loaded>
    </>
  );
}
