import type { ReactNode } from "react";

const TONES = {
  good: "bg-good text-good-ink",
  wait: "bg-wait text-wait-ink",
  warn: "bg-warn text-warn-ink",
  bad: "bg-bad text-bad-ink",
  calm: "bg-calm text-calm-ink",
};
export type Tone = keyof typeof TONES;

export function StatusBadge({ tone = "calm", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={`inline-block rounded-md px-2.5 py-0.5 text-sm font-medium whitespace-nowrap ${TONES[tone]}`}>
      {children}
    </span>
  );
}
