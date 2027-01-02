import { useId, type ReactNode } from "react";

export type FieldTexts = { label: string; hint?: string; error?: string };
type Inner = { id: string; "aria-invalid"?: true; "aria-describedby"?: string };
type Props = FieldTexts & { className?: string; children: (props: Inner) => ReactNode };

export const fieldLook = "w-full rounded-lg border border-field bg-white px-3.5 text-ink aria-invalid:border-bad-ink";

/** The label above a field, and the hint or error below it. */
export function Field({ label, hint, error, className = "", children }: Props) {
  const id = useId();
  const note = error ?? hint;
  return (
    <div className={`flex min-w-0 flex-col gap-1.5 ${className}`}>
      <label htmlFor={id} className="font-medium">
        {label}
      </label>
      {children({
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": note ? `${id}-note` : undefined,
      })}
      {note && (
        <span id={`${id}-note`} className={`text-sm ${error ? "text-bad-ink" : "text-quiet"}`}>
          {note}
        </span>
      )}
    </div>
  );
}
