import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Loaded, useChange } from "@whatsapp/features";
import { Button, Card, ErrorMessage, Facts, PageHeader, StatusBadge, showNumber, showTime, type Tone } from "@whatsapp/ui";
import { useQuery } from "@tanstack/react-query";

type Status = Schemas["AccountStatusDto"];

const CONNECTIONS: Record<Status["connection"], readonly [text: string, tone: Tone]> = {
  working: ["Connected", "good"],
  old: ["Not checked for some hours", "warn"],
  failing: ["Not connected", "bad"],
  not_checked: ["Not checked yet", "calm"],
  not_set_up: ["Not set up", "warn"],
};
const QUALITY: Record<string, readonly [text: string, tone: Tone]> = { GREEN: ["Good", "good"], YELLOW: ["Medium", "warn"], RED: ["Bad", "bad"] };
const STOPPED_BECAUSE: Record<string, string> = {
  token_expired: "The WhatsApp access token no longer works. Put a new one on the server, then start again.",
  payment_problem: "Meta reports a problem with the payment. Solve it at Meta, then start again.",
  account_restricted: "Meta restricted the account. Read the reason in WhatsApp Manager, then start again.",
  number_restricted: "Meta restricted the number. Read the reason in WhatsApp Manager, then start again.",
};

export function WhatsappSettingsPage() {
  const status = useQuery({ queryKey: ["whatsapp"], queryFn: () => api.get<Status>("/settings/whatsapp"), refetchInterval: 60_000 });
  return (
    <>
      <PageHeader title="WhatsApp settings" text="The connection between this software and your WhatsApp number." />
      <Loaded from={status}>
        {(account) => (
          <div className="grid items-start gap-6 xl:grid-cols-[4fr_3fr]">
            <Connection account={account} />
            <div className="flex min-w-0 flex-col gap-6">
              <EmergencyStop account={account} />
              <Card title="Access token">
                <p className="text-quiet">The WhatsApp token is kept only on the server. It is never shown here.</p>
              </Card>
            </div>
          </div>
        )}
      </Loaded>
    </>
  );
}

function Connection({ account }: { account: Status }) {
  const [text, tone] = CONNECTIONS[account.connection];
  const quality = QUALITY[account.quality_rating ?? ""];
  const limit = account.is_unlimited ? "No limit" : account.daily_limit ? `${showNumber(account.daily_limit)} customers in 24 hours` : "Not known";
  return (
    <Card title="Connection" action={<StatusBadge tone={tone}>{text}</StatusBadge>}>
      {account.connection === "not_set_up" ? (
        <p>These settings are missing on the server: {account.missing_settings?.join(", ")}.</p>
      ) : (
        <>
          {account.check_error && <ErrorMessage>{account.check_error === "no_answer" ? "Meta did not answer the last check." : "Meta refused the last check."}</ErrorMessage>}
          <Facts
            rows={[
              ["Number", account.display_phone ?? "Not known"],
              ["Status at Meta", account.number_status ?? "Not known"],
              ["Quality", quality ? <StatusBadge tone={quality[1]}>{quality[0]}</StatusBadge> : "Not known"],
              ["Daily limit", limit],
              ["Last check", showTime(account.checked_at ?? null) || "Never"],
            ]}
          />
          <p className="text-quiet">While the background programs run, we ask Meta every hour.</p>
        </>
      )}
    </Card>
  );
}

function EmergencyStop({ account }: { account: Status }) {
  const resume = useChange(() => api.post<Status>("/settings/whatsapp/resume"));
  return (
    <Card title="Emergency stop" action={<StatusBadge tone={account.sending_paused ? "bad" : "good"}>{account.sending_paused ? "Sending is stopped" : "Sending is on"}</StatusBadge>}>
      {account.sending_paused ? (
        <>
          <p>{STOPPED_BECAUSE[account.pause_reason ?? ""] ?? account.pause_reason}</p>
          <p className="text-quiet">Stopped since {showTime(account.paused_at ?? null)}. Before we start again, we ask Meta if everything works.</p>
          <Button look="main" busy={resume.isPending} onClick={() => resume.mutate()}>
            Start sending again
          </Button>
        </>
      ) : (
        <p className="text-quiet">If the token expires, a payment fails or Meta restricts the number, all sending stops by itself. You get an alert, and a button to start again appears here.</p>
      )}
      {resume.error && <ErrorMessage>{errorText(resume.error)}</ErrorMessage>}
    </Card>
  );
}
