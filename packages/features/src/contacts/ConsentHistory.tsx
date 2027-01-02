import type { Schemas } from "@whatsapp/api-client";
import { StatusBadge, showTime } from "@whatsapp/ui";
import { SOURCES } from "./ConsentDialog";

const ACTIONS = {
  granted: ["Agreed", "good"],
  opted_out: ["Said STOP", "bad"],
  restored: ["Agreed again, STOP undone", "good"],
} as const;
const MORE_SOURCES: Record<string, string> = {
  ...SOURCES,
  whatsapp_reply: "The customer wrote STOP on WhatsApp",
  whatsapp: "WhatsApp told us that the customer wants no offers",
};

export function ConsentHistory({ events }: { events: Schemas["ConsentHistoryDto"][] }) {
  if (!events.length) return <p className="text-quiet">Nothing is saved yet.</p>;
  return (
    <ul className="flex flex-col divide-y divide-line">
      {events.map(({ action, source, proof_note, recorded_by, occurred_at }) => (
        <li key={occurred_at + action} className="flex flex-wrap gap-x-4 gap-y-1.5 py-3.5">
          <span className="w-38 text-quiet">{showTime(occurred_at)}</span>
          <span className="flex min-w-0 flex-1 basis-60 flex-col items-start gap-1">
            <StatusBadge tone={ACTIONS[action][1]}>{ACTIONS[action][0]}</StatusBadge>
            <span className="break-words">
              {MORE_SOURCES[source] ?? source}
              {proof_note && `: ${proof_note}`}
              {recorded_by && <span className="text-quiet"> Saved by {recorded_by}.</span>}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
