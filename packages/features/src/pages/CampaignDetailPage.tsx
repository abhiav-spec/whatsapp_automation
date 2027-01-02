import {
  AudienceText,
  BackLink,
  CampaignActionDialog,
  CampaignForm,
  CampaignStatusBadge,
  Loaded,
  MessagePreview,
  PAUSED_BECAUSE,
  useCampaign,
  useCampaignReport,
  useIsAdmin,
  type Campaign,
  type CampaignAction,
} from "../index";
import { Button, Card, Facts, Numbers, PageHeader, buttonLook, showMoney, showNumber, showTime } from "@whatsapp/ui";
import { useState } from "react";
import { Link, useParams } from "react-router";

const BUTTONS: Partial<Record<Campaign["status"], CampaignAction[]>> = {
  draft: ["cancel"],
  pending_approval: ["approve", "cancel"],
  scheduled: ["pause", "cancel"],
  sending: ["pause", "cancel"],
  paused: ["resume", "cancel"],
};
const BUTTON_TEXT = { pause: "Pause", resume: "Go on", cancel: "Cancel campaign", approve: "Approve" };

export function CampaignDetailPage() {
  const { id = "" } = useParams();
  const [dialog, setDialog] = useState<CampaignAction | null>(null);
  const isAdmin = useIsAdmin();
  return (
    <Loaded from={useCampaign(id)}>
      {(campaign) => {
        const isDraft = campaign.status === "draft";
        return (
          <>
            <PageHeader
              back={<BackLink to="/campaigns">Campaigns</BackLink>}
              title={campaign.name}
              text={isDraft ? "This is a draft. Nothing is sent before you confirm." : `Created on ${showTime(campaign.created_at)}.`}
            >
              {!isDraft && (
                <Link to={`/campaigns/${id}/report`} className={buttonLook()}>
                  Open report
                </Link>
              )}
              {BUTTONS[campaign.status]?.filter((action) => isAdmin || action !== "approve").map((action) => (
                <Button key={action} look={action === "cancel" ? "danger" : action === "pause" ? "plain" : "main"} onClick={() => setDialog(action)}>
                  {BUTTON_TEXT[action]}
                </Button>
              ))}
            </PageHeader>
            {isDraft ? <CampaignForm key={id} draft={campaign} onCreated={() => {}} /> : <Details campaign={campaign} />}
            {dialog && <CampaignActionDialog id={id} action={dialog} onClose={() => setDialog(null)} />}
          </>
        );
      }}
    </Loaded>
  );
}

function Details({ campaign }: { campaign: Campaign }) {
  const report = useCampaignReport(campaign.id);
  return (
    <div className="grid items-start gap-6 xl:grid-cols-[5fr_3fr]">
      <Card title="Progress" action={<CampaignStatusBadge status={campaign.status} />}>
        {campaign.status === "pending_approval" && <p className="rounded-lg bg-warn px-4 py-3 text-warn-ink">Nothing is sent until an admin approves this campaign.</p>}
        {campaign.pause_reason && (
          <p className="rounded-lg bg-warn px-4 py-3 text-warn-ink">{PAUSED_BECAUSE[campaign.pause_reason] ?? campaign.pause_reason}</p>
        )}
        <Loaded from={report}>
          {({ totals }) => {
            const done = totals.customers - totals.waiting;
            return (
              <>
                <label className="flex flex-col gap-2 text-quiet">
                  {showNumber(done)} of {showNumber(totals.customers)} messages are done
                  <progress value={done} max={totals.customers || 1} className="h-3.5 w-full appearance-none overflow-hidden rounded-full bg-calm [&::-moz-progress-bar]:bg-brand [&::-webkit-progress-bar]:bg-calm [&::-webkit-progress-value]:bg-brand" />
                </label>
                <Numbers
                  rows={[
                    ["Waiting", showNumber(totals.waiting)],
                    ["Sent", showNumber(totals.sent)],
                    ["Delivered", showNumber(totals.delivered)],
                    ["Read", showNumber(totals.read)],
                    ["Failed", showNumber(totals.failed)],
                    ["Skipped", showNumber(totals.skipped)],
                    ["No clear result", showNumber(totals.unknown)],
                  ]}
                />
              </>
            );
          }}
        </Loaded>
        <p className="text-quiet">Pause stops messages that still wait. Cancel stops them for good. A message that is already sent cannot be called back.</p>
      </Card>
      <div className="flex min-w-0 flex-col gap-6">
        <Card title="Message">
          <MessagePreview body={campaign.body} variables={campaign.variables} />
          <Facts rows={[["Template", campaign.template_name]]} />
        </Card>
        <Card title="Details">
          <Facts
            rows={[
              ["Created by", report.data?.created_by_name],
              ["Customers", <AudienceText audience={campaign.audience} />],
              ["Confirmed", showTime(campaign.confirmed_at)],
              ...(campaign.scheduled_at ? [["Planned for", showTime(campaign.scheduled_at)] as const] : []),
              ...(campaign.approved_at ? [["Approved", showTime(campaign.approved_at)] as const] : []),
              ...(campaign.started_at ? [["Started", showTime(campaign.started_at)] as const] : []),
              ...(campaign.completed_at ? [["Finished", showTime(campaign.completed_at)] as const] : []),
              ["Estimated cost", showMoney(campaign.estimated_cost)],
            ]}
          />
        </Card>
      </div>
    </div>
  );
}
