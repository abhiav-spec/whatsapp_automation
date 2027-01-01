import type { ReactNode } from "react";

type Props = { title?: string; action?: ReactNode; children: ReactNode; className?: string };

export function Card({ title, action, children, className = "" }: Props) {
  return (
    <section className={`flex min-w-0 flex-col gap-4 rounded-xl border border-line bg-white p-5 sm:p-6 ${className}`}>
      {title && (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
