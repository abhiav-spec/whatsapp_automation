import type { Schemas } from "@whatsapp/api-client";
import { StatusBadge, type Tone } from "@whatsapp/ui";

type Status = Schemas["ConsentStatus"];

const STATUSES: Record<Status, readonly [text: string, tone: Tone]> = {
  granted: ["Agreed", "good"],
  none: ["Not asked yet", "calm"],
  opted_out: ["Said STOP", "bad"],
};
export const CONSENT_FILTER = [
  ["", "All customers"],
  ...Object.entries(STATUSES).map(([value, [text]]) => [value, text] as const),
] as const;

export function ConsentBadge({ status }: { status: Status }) {
  const [text, tone] = STATUSES[status];
  return <StatusBadge tone={tone}>{text}</StatusBadge>;
}
