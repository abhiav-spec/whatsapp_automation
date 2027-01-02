import { showTime } from "@whatsapp/ui";
import { REASONS, customerName, type FollowUp } from "./useFollowUps";

type Props = { items: FollowUp[]; chosenId: string; onChoose: (id: string) => void };

export function FollowUpList({ items, chosenId, onChoose }: Props) {
  return (
    <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-white">
      {items.map((item) => (
        <li key={item.id}>
          <button
            type="button"
            aria-current={item.id === chosenId}
            onClick={() => onChoose(item.id)}
            className="flex w-full flex-col gap-1 px-4 py-3.5 text-left hover:bg-head aria-[current=true]:bg-good"
          >
            <span className="flex w-full justify-between gap-3">
              <span className="min-w-0 font-semibold break-words">{customerName(item)}</span>
              <span className="whitespace-nowrap text-quiet">{showTime(item.created_at)}</span>
            </span>
            <span>{REASONS[item.reason] ?? item.reason}</span>
            <span className="text-quiet">{item.assigned_to_name ?? "Nobody yet"}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
