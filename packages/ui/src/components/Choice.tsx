import type { ComponentProps, ReactNode } from "react";

type Props = ComponentProps<"input"> & { type: "radio" | "checkbox"; text: ReactNode; hint?: string };

/** A radio button or a box to tick. The whole text can be pressed. */
export function Choice({ text, hint, ...rest }: Props) {
  return (
    <label className="flex min-h-8 cursor-pointer items-start gap-3">
      <input {...rest} className="mt-0.5 size-5 flex-none accent-brand" />
      <span className="flex min-w-0 flex-col break-words">
        {text}
        {hint && <span className="text-quiet">{hint}</span>}
      </span>
    </label>
  );
}
