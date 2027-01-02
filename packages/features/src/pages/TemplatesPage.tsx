import { api, errorText, query, type Page, type Schemas } from "@whatsapp/api-client";
import { Loaded, SearchField, languageName, useChange, useFilters, useIsAdmin, type Template } from "../index";
import { Button, Card, EmptyState, ErrorMessage, PageHeader, Pagination, Select, StatusBadge, Table, showTime, type Column } from "@whatsapp/ui";
import { keepPreviousData, useQuery } from "@tanstack/react-query";

const PROBLEMS: Record<Schemas["Problem"], string> = {
  not_approved: "Not approved by Meta",
  login_code: "Cannot be used: only for login codes",
  header_needs_file: "Cannot be used: has a picture or file",
  header_variable: "Cannot be used: has a gap in the title",
  button_variable: "Cannot be used: has a gap in a button",
  not_supported: "Cannot be used: kind not supported",
};
const COLUMNS: Column<Template>[] = [
  { title: "Name", cell: ({ name }) => <span className="break-all">{name}</span> },
  { title: "Text", cell: ({ body }) => <span className="break-words whitespace-pre-wrap">{body}</span> },
  { title: "Language", cell: ({ language }) => languageName(language) },
  {
    title: "Status",
    cell: ({ can_use, problem }) => (can_use ? <StatusBadge tone="good">Ready to use</StatusBadge> : <StatusBadge tone="warn">{problem ? PROBLEMS[problem] : "Cannot be used"}</StatusBadge>),
  },
];

export function TemplatesPage() {
  const { filters, page, change } = useFilters("search", "include_unapproved");
  const templates = useQuery({
    queryKey: ["templates", filters, page],
    queryFn: () => api.get<Page<Template>>(`/templates${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
  });
  const isAdmin = useIsAdmin();
  const sync = useChange(() => api.post<Schemas["SyncTemplatesDto"]>("/templates/sync"));
  return (
    <>
      <PageHeader title="Templates" text={isAdmin ? "Message texts that Meta approved. You write new ones in WhatsApp Manager." : "Message texts that Meta approved. Ask an admin if you need a new one."}>
        {isAdmin && (
          <Button look="main" busy={sync.isPending} onClick={() => sync.mutate()}>
            Copy from Meta now
          </Button>
        )}
      </PageHeader>
      {sync.error && <ErrorMessage>{errorText(sync.error)}</ErrorMessage>}
      {sync.data && (
        <p role="status" className="rounded-lg bg-good px-4 py-3 text-good-ink">
          Copied. Meta has {sync.data.total} templates, {sync.data.approved} of them approved. New: {sync.data.added}, changed: {sync.data.changed}, removed: {sync.data.removed}.
        </p>
      )}
      <Card>
        <div className="flex flex-wrap items-end gap-4">
          <SearchField value={filters.search} placeholder="Name or text" onSearch={(search) => change({ search })} />
          <Select
            label="Show"
            value={filters.include_unapproved}
            onChange={(e) => change({ include_unapproved: e.target.value })}
            options={[
              ["", "Only approved"],
              ["true", "All templates"],
            ]}
          />
        </div>
      </Card>
      <Loaded from={templates}>
        {(found) =>
          found.total ? (
            <>
              <Table label="Templates" columns={COLUMNS} rows={found.items} rowKey={({ id }) => id} />
              <Pagination {...found} onPage={(next) => change({ page: next })} />
              <p className="text-quiet">Copied from Meta on {showTime(found.items[0]?.synced_at ?? null)}. This also happens by itself once a day.</p>
            </>
          ) : (
            <EmptyState title={filters.search ? "No template fits. Try another search." : isAdmin ? "There are no templates here. Copy them from Meta." : "There are no templates yet. Ask an admin to copy them from Meta."} />
          )
        }
      </Loaded>
    </>
  );
}
