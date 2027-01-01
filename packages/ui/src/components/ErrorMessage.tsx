import type { ReactNode } from "react";

/** A screen reader reads it out as soon as it appears. */
export function ErrorMessage({ children }: { children: ReactNode }) {
  return (
    <div role="alert" className="flex gap-3 rounded-lg bg-bad px-4 py-3.5 text-bad-ink">
      <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden className="mt-0.5 size-5 flex-none">
        <circle cx="10" cy="10" r="8" />
        <path d="M10 6v5M10 14v.01" />
      </svg>
      <div>{children}</div>
    </div>
  );
}
