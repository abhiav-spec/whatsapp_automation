import type { Schemas } from "@whatsapp/api-client";
import { StatusBadge, type Tone } from "@whatsapp/ui";

type Status = Schemas["CampaignStatus"];

const STATUSES: Record<Status, readonly [text: string, tone: Tone]> = {
  draft: ["Draft", "calm"],
  pending_approval: ["Needs approval", "warn"],
  scheduled: ["Scheduled", "wait"],
  sending: ["Sending", "wait"],
  paused: ["Paused", "warn"],
  completed: ["Completed", "good"],
  cancelled: ["Cancelled", "calm"],
};

export const CAMPAIGN_STATUS_FILTER = [["", "All"], ...Object.entries(STATUSES).map(([value, [text]]) => [value, text] as const)] as const;

export function CampaignStatusBadge({ status }: { status: Status }) {
  const [text, tone] = STATUSES[status];
  return <StatusBadge tone={tone}>{text}</StatusBadge>;
}
