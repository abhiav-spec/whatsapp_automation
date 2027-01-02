import { AudienceText, CampaignActionDialog, Loaded, MessagePreview, TextLink, useCampaign, useCampaigns, useFilters, type CampaignRow } from "@whatsapp/features";
import { Button, Card, EmptyState, Facts, Numbers, PageHeader, Pagination, showMoney, showNumber, showTime } from "@whatsapp/ui";
import { useState } from "react";

export function ApprovalsPage() {
  const { page, change } = useFilters();
  return (
    <>
      <PageHeader title="Approvals" text="Campaigns of staff wait here until an admin says yes." />
      <Loaded from={useCampaigns({ status: "pending_approval" }, page)}>
        {(found) =>
          found.total ? (
            <>
              {found.items.map((campaign) => (
                <Waiting key={campaign.id} campaign={campaign} />
              ))}
              <Pagination {...found} onPage={(next) => change({ page: next })} />
            </>
          ) : (
            <EmptyState title="No campaign waits for approval." />
          )
        }
      </Loaded>
      <p className="text-quiet">This page is used only when approval is switched on for the server. It is off at the start.</p>
    </>
  );
}

function Waiting({ campaign }: { campaign: CampaignRow }) {
  const { id, name } = campaign;
  const details = useCampaign(id);
  const [dialog, setDialog] = useState<"approve" | "cancel" | null>(null);
  return (
    <Card title={name} action={<TextLink to={`/campaigns/${id}`}>Open campaign</TextLink>}>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-5">
          <Numbers
            rows={[
              ["will get it", details.data ? showNumber(details.data.messages.queued ?? 0) : "…"],
              ["estimated cost", showMoney(campaign.estimated_cost)],
            ]}
          />
          <Facts
            rows={[
              ["Created by", campaign.created_by_name],
              ["Asked on", showTime(campaign.confirmed_at)],
              ["Customers", <AudienceText audience={campaign.audience} />],
              ["Sending time", showTime(campaign.scheduled_at) || "As soon as you approve"],
              ["Template", campaign.template_name],
            ]}
          />
          <div className="flex flex-wrap gap-3">
            <Button look="main" disabled={!details.data} onClick={() => setDialog("approve")}>
              Approve
            </Button>
            <Button look="danger" onClick={() => setDialog("cancel")}>
              Say no and cancel
            </Button>
          </div>
        </div>
        <Loaded from={details}>{({ body, variables }) => <MessagePreview body={body} variables={variables} />}</Loaded>
      </div>
      {dialog && <CampaignActionDialog id={id} action={dialog} onClose={() => setDialog(null)} />}
    </Card>
  );
}
