import { api, query, type Schemas } from "@whatsapp/api-client";
import { BackLink, Loaded, TextLink, useUsers } from "@whatsapp/features";
import { Button, EmptyState, PageHeader, Table, showNumber, showTime, type Column } from "@whatsapp/ui";
import { useInfiniteQuery, type UseQueryResult } from "@tanstack/react-query";
import { useParams } from "react-router";

type Action = Schemas["ActionDto"];

const ACTIONS: Record<string, string> = {
  "auth.login": "Logged in",
  "auth.logout": "Logged out",
  "auth.account_locked": "Account locked after wrong tries",
  "auth.password_changed": "Changed the password",
  "auth.refresh_token_reused": "A login was used twice, so it was ended",
  "auth.otp_set_up": "Connected an authenticator app",
  "auth.recovery_code_used": "Logged in with a recovery code",
  "user.created": "Created an account",
  "user.renamed": "Renamed an account",
  "user.disabled": "Disabled an account",
  "user.enabled": "Enabled an account",
  "user.password_reset": "Gave a new password",
  "user.otp_reset": "Reset an OTP",
  "contact.created": "Added a customer",
  "contact.updated": "Changed a customer",
  "contact.exported": "Downloaded customers",
  "contact.imported": "Uploaded a file",
  "contact.erase": "Erased a customer",
  "tag.created": "Created a tag",
  "consent.granted": "Saved a consent",
  "consent.opted_out": "Saved a STOP",
  "consent.restored": "Undid a STOP",
  "whatsapp.sending_resumed": "Started sending again",
  "template.synced": "Copied templates from Meta",
  "campaign.created": "Created a campaign",
  "campaign.updated": "Changed a campaign",
  "campaign.tested": "Sent a test message",
  "campaign.confirmed": "Confirmed a campaign",
  "campaign.approved": "Approved a campaign",
  "campaign.paused": "Paused a campaign",
  "campaign.resumed": "Went on with a campaign",
  "campaign.cancelled": "Cancelled a campaign",
  "campaign.report_exported": "Downloaded a report",
  "auto_reply.created": "Added an automatic reply",
  "auto_reply.updated": "Changed an automatic reply",
  "follow_up.closed": "Closed a follow-up",
  "alert.resolved": "Marked an alert as solved",
};
const PAGES: Record<string, [address: string, text: string]> = {
  campaign: ["/campaigns", "Open campaign"],
  contact: ["/customers", "Open customer"],
};

function Details({ action, record_type, record_id, details }: Action) {
  const page = PAGES[record_type ?? ""];
  if (page && record_id && action !== "contact.erase") return <TextLink to={`${page[0]}/${record_id}`}>{page[1]}</TextLink>;
  const numbers = Object.entries(details).filter(([, value]) => typeof value === "number");
  return numbers.map(([name, value]) => `${name.replaceAll("_", " ")}: ${showNumber(value as number)}`).join(", ");
}

const COLUMNS: Column<Action>[] = [
  { title: "Time", cell: ({ created_at }) => <span className="font-normal whitespace-nowrap">{showTime(created_at)}</span> },
  { title: "What", cell: ({ action }) => ACTIONS[action] ?? action },
  { title: "Details", cell: Details },
  { title: "IP address", cell: ({ ip_address }) => ip_address },
];

export function StaffActivityPage() {
  const { id = "" } = useParams();
  const { data: users } = useUsers();
  const activity = useInfiniteQuery({
    queryKey: ["activity", id],
    queryFn: ({ pageParam }) => api.get<Schemas["UserActivityDto"]>(`/users/${id}/activity${query({ before: pageParam })}`),
    initialPageParam: undefined as number | undefined,
    getNextPageParam: (last) => last.next_before ?? undefined,
    select: ({ pages }) => pages.flatMap(({ items }) => items),
  });
  const name = users?.find((user) => user.id === id)?.name;
  return (
    <>
      <PageHeader back={<BackLink to="/staff">Staff</BackLink>} title={name ? `Activity of ${name}` : "Activity"} text="The newest first." />
      <Loaded from={activity as UseQueryResult<Action[]>}>
        {(actions) => (actions.length ? <Table label="Activity" columns={COLUMNS} rows={actions} rowKey={(row) => String(row.id)} /> : <EmptyState title="There is no activity yet." />)}
      </Loaded>
      {activity.hasNextPage && (
        <Button className="self-start" busy={activity.isFetchingNextPage} onClick={() => void activity.fetchNextPage()}>
          Show older
        </Button>
      )}
    </>
  );
}
