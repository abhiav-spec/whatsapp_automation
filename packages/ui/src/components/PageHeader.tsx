import type { ReactNode } from "react";

type Props = { title: string; text?: string; children?: ReactNode };

/** The title of a page, with its buttons on the right. */
export function PageHeader({ title, text, children }: Props) {
  return (
    <header className="flex flex-wrap items-end gap-x-6 gap-y-4">
      <div className="flex flex-auto flex-col gap-1.5">
        <h1 className="text-[28px] leading-tight font-semibold tracking-tight">{title}</h1>
        {text && <p className="max-w-[62ch] text-quiet">{text}</p>}
      </div>
      {children && <div className="flex flex-wrap items-end gap-3">{children}</div>}
    </header>
  );
}
