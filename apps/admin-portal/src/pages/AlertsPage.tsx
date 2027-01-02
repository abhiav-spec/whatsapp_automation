import { api, errorText, query, type Page, type Schemas } from "@whatsapp/api-client";
import { Loaded, useChange, useFilters } from "@whatsapp/features";
import { Button, Card, EmptyState, ErrorMessage, PageHeader, Pagination, Table, buttonLook, showTime, type Column } from "@whatsapp/ui";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link } from "react-router";

type Alert = Schemas["AlertDto"];

const useAlerts = (resolved: "true" | "false", page: number) =>
  useQuery({
    queryKey: ["alerts", resolved, page],
    queryFn: () => api.get<Page<Alert>>(`/alerts${query({ resolved, page })}`),
    placeholderData: keepPreviousData,
  });

const SOLVED: Column<Alert>[] = [
  { title: "Problem", cell: ({ message }) => <span className="font-normal">{message}</span> },
  { title: "Since", cell: ({ created_at }) => showTime(created_at) },
  { title: "Solved", cell: ({ resolved_at }) => showTime(resolved_at) },
  { title: "By", cell: ({ resolved_by_name }) => resolved_by_name ?? "By itself" },
];

export function AlertsPage() {
  const { filters, page, change } = useFilters("open");
  const openPage = Math.max(1, Number(filters.open) || 1);
  return (
    <>
      <PageHeader title="Alerts" text="Problems that an admin must look at." />
      <Loaded from={useAlerts("false", openPage)}>
        {(found) =>
          found.total ? (
            <>
              {found.items.map((alert) => (
                <OpenAlert key={alert.id} alert={alert} />
              ))}
              {found.total > found.page_size && <Pagination {...found} onPage={(next) => change({ open: next, page })} />}
            </>
          ) : (
            <EmptyState title="There are no open problems." />
          )
        }
      </Loaded>
      <section className="flex flex-col gap-3.5">
        <h2 className="text-lg font-semibold">Solved</h2>
        <Loaded from={useAlerts("true", page)}>
          {(found) =>
            found.total ? (
              <>
                <Table label="Solved alerts" columns={SOLVED} rows={found.items} rowKey={({ id }) => id} />
                <Pagination {...found} onPage={(next) => change({ page: next })} />
              </>
            ) : (
              <p className="text-quiet">Nothing yet.</p>
            )
          }
        </Loaded>
      </section>
    </>
  );
}

const ABOUT_ACCOUNT = new Set(["token_expired", "payment_problem", "account_restricted", "number_restricted"]);

/** The page where this problem can be solved. */
function placeOf(key: string): [address: string, text: string] | null {
  const [kind, id] = key.split(":");
  if (kind === "campaign" && id) return [`/campaigns/${id}`, "Open campaign"];
  return ABOUT_ACCOUNT.has(key) ? ["/settings", "Open WhatsApp settings"] : null;
}

function OpenAlert({ alert }: { alert: Alert }) {
  const solve = useChange(() => api.post(`/alerts/${alert.id}/resolve`));
  const place = placeOf(alert.key);
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-4">
        <div className="flex min-w-0 flex-1 basis-80 flex-col gap-1">
          <p className="text-[17px] font-semibold break-words">{alert.message}</p>
          <span className="text-sm text-quiet">Since {showTime(alert.created_at)}</span>
        </div>
        <div className="flex flex-wrap gap-2.5">
          {place && (
            <Link to={place[0]} className={buttonLook()}>
              {place[1]}
            </Link>
          )}
          <Button look="main" busy={solve.isPending} onClick={() => solve.mutate()}>
            Mark as solved
          </Button>
        </div>
      </div>
      {solve.error && <ErrorMessage>{errorText(solve.error)}</ErrorMessage>}
    </Card>
  );
}
