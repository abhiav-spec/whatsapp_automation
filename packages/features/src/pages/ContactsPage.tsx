import { api, errorText, query, type Schemas } from "@whatsapp/api-client";
import { CONSENT_FILTER, ConsentBadge, CreateContactDialog, Loaded, SearchField, TextLink, useContacts, useFilters, useIsAdmin, useTags } from "../index";
import { Button, Card, EmptyState, ErrorMessage, PageHeader, Pagination, Select, StatusBadge, Table, buttonLook, showDay, showPhone, type Column } from "@whatsapp/ui";
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

const COLUMNS: Column<Schemas["ContactDto"]>[] = [
  { title: "Name", cell: ({ id, name }) => <TextLink to={`/customers/${id}`}>{name ?? "No name"}</TextLink> },
  { title: "Phone", cell: ({ phone }) => <span className="whitespace-nowrap">{showPhone(phone)}</span> },
  { title: "Offers", cell: ({ consent_status }) => <ConsentBadge status={consent_status} /> },
  {
    title: "Tags",
    cell: ({ tags }) => (
      <span className="flex flex-wrap gap-1.5">
        {tags.map(({ id, name }) => (
          <StatusBadge key={id}>{name}</StatusBadge>
        ))}
      </span>
    ),
  },
  { title: "Last interested", cell: ({ last_interested_at }) => showDay(last_interested_at) },
  { title: "Added", cell: ({ created_at }) => showDay(created_at) },
];

export function ContactsPage() {
  const { filters, page, change } = useFilters("search", "tag_id", "consent_status");
  const contacts = useContacts(filters, page);
  const { data: tags = [] } = useTags();
  const [isAdding, setIsAdding] = useState(false);
  const isAdmin = useIsAdmin();
  const navigate = useNavigate();
  const save = useMutation({ mutationFn: () => api.download(`/contacts/export${query(filters)}`, "customers.csv") });
  return (
    <>
      <PageHeader title="Customers" text="Campaigns go only to those who agreed.">
        {isAdmin && (
          <Button busy={save.isPending} onClick={() => save.mutate()}>
            Download CSV
          </Button>
        )}
        <Link to="/customers/upload" className={buttonLook()}>
          Upload file
        </Link>
        <Button look="main" onClick={() => setIsAdding(true)}>
          Add customer
        </Button>
      </PageHeader>
      {save.error && <ErrorMessage>{errorText(save.error)}</ErrorMessage>}
      <Card>
        <div className="flex flex-wrap items-end gap-4">
          <SearchField value={filters.search} placeholder="Name or number" onSearch={(search) => change({ search })} />
          <Select label="Tag" value={filters.tag_id} onChange={(e) => change({ tag_id: e.target.value })} options={[["", "All tags"], ...tags.map(({ id, name }) => [id, name] as const)]} />
          <Select label="Offers" value={filters.consent_status} onChange={(e) => change({ consent_status: e.target.value })} options={CONSENT_FILTER} />
        </div>
      </Card>
      <Loaded from={contacts}>
        {(found) =>
          found.total ? (
            <>
              <Table label="Customers" columns={COLUMNS} rows={found.items} rowKey={({ id }) => id} />
              <Pagination {...found} onPage={(next) => change({ page: next })} />
            </>
          ) : (
            <EmptyState title={Object.values(filters).some(Boolean) ? "No customer fits. Try another search." : "There are no customers yet. Add one or upload a file."} />
          )
        }
      </Loaded>
      {isAdding && <CreateContactDialog onClose={() => setIsAdding(false)} onDone={({ id }) => void navigate(`/customers/${id}`)} />}
    </>
  );
}
