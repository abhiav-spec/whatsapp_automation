import { FollowUpDetails, FollowUpList, Loaded, useFilters, useFollowUps, useIsAdmin, useUsers } from "../index";
import { EmptyState, PageHeader, Pagination, Select } from "@whatsapp/ui";

const STATUSES = [
  ["", "Open"],
  ["closed", "Closed"],
] as const;

export function FollowUpsPage() {
  const { filters, page, change } = useFilters("status", "assigned_to", "chosen");
  const { chosen, ...wanted } = filters;
  const followUps = useFollowUps(wanted, page);
  const { data: users = [] } = useUsers();
  const isAdmin = useIsAdmin();
  return (
    <>
      <PageHeader title="Follow-ups" text={filters.status ? "These are done. The newest comes first." : "These customers need a call. Who waits longest comes first."}>
        <Select label="Show" value={filters.status} onChange={(e) => change({ status: e.target.value, chosen: "" })} options={STATUSES} />
        {isAdmin && (
          <Select
            label="For"
            value={filters.assigned_to}
            onChange={(e) => change({ assigned_to: e.target.value, chosen: "" })}
            options={[["", "Everybody"], ["nobody", "Nobody yet"], ...users.map(({ id, name }) => [id, name] as const)]}
          />
        )}
      </PageHeader>
      <Loaded from={followUps}>
        {(found) => {
          const item = found.items.find(({ id }) => id === chosen) ?? found.items[0];
          if (!item) return <EmptyState title={filters.status ? "Nothing is closed yet." : "No customer waits for a call."} />;
          return (
            <div className="grid items-start gap-6 xl:grid-cols-[2fr_3fr]">
              <div className="flex min-w-0 flex-col gap-4">
                <FollowUpList items={found.items} chosenId={item.id} onChoose={(id) => change({ chosen: id, page })} />
                <Pagination {...found} onPage={(next) => change({ page: next, chosen: "" })} />
              </div>
              <FollowUpDetails key={item.id} item={item} onClosed={() => change({ chosen: "", page })} />
            </div>
          );
        }}
      </Loaded>
    </>
  );
}
