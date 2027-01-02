import { api, errorText } from "@whatsapp/api-client";
import { BackLink, CampaignStatusBadge, FailureReasons, Loaded, ReportTotals, useCampaignReport } from "@whatsapp/features";
import { Button, Card, ErrorMessage, Facts, Numbers, PageHeader, showDay, showMoney, showNumber } from "@whatsapp/ui";
import { useMutation } from "@tanstack/react-query";
import { useParams } from "react-router";

export function CampaignReportPage() {
  const { id = "" } = useParams();
  const save = useMutation({ mutationFn: () => api.download(`/campaigns/${id}/report/export`, "campaign-report.csv") });
  return (
    <Loaded from={useCampaignReport(id)}>
      {(report) => (
        <>
          <PageHeader
            back={<BackLink to={`/campaigns/${id}`}>Campaign</BackLink>}
            title={`Report: ${report.name}`}
            text={`Created by ${report.created_by_name}.${report.started_at ? ` Started on ${showDay(report.started_at)}.` : " Not started yet."}`}
          >
            <Button busy={save.isPending} onClick={() => save.mutate()}>
              Download CSV
            </Button>
          </PageHeader>
          {save.error && <ErrorMessage>{errorText(save.error)}</ErrorMessage>}
          <div className="grid items-start gap-6 xl:grid-cols-[5fr_3fr]">
            <div className="flex min-w-0 flex-col gap-6">
              <Card title="Messages" action={<CampaignStatusBadge status={report.status} />}>
                <p className="text-quiet">{showNumber(report.totals.customers)} customers were chosen.</p>
                <ReportTotals totals={report.totals} outOf={report.totals.customers} />
                <p className="text-quiet">The real number of readers is higher, because people can switch off read receipts.</p>
              </Card>
              <Card title="Problems">
                <FailureReasons report={report} />
              </Card>
            </div>
            <div className="flex min-w-0 flex-col gap-6">
              <Card title="Answers">
                <Numbers
                  rows={[
                    ["wrote back", showNumber(report.replied)],
                    ["said STOP", showNumber(report.opted_out)],
                  ]}
                />
                <p className="text-quiet">Counted for 7 days after the message.</p>
              </Card>
              <Card title="Cost">
                <Facts
                  rows={[
                    ["Estimated before sending", showMoney(report.estimated_cost)],
                    ["For delivered messages", showMoney(report.cost_of_delivered)],
                  ]}
                />
                <p className="text-quiet">Both are estimates with GST. Only the invoice from Meta is exact.</p>
              </Card>
            </div>
          </div>
        </>
      )}
    </Loaded>
  );
}
