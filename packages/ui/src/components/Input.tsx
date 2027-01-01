import { useId, useState, type ComponentProps } from "react";

export const fieldLook =
  "min-h-12 w-full rounded-lg border border-field bg-white px-3.5 text-base text-ink aria-invalid:border-bad-ink";

type Props = ComponentProps<"input"> & { label: string; hint?: string; error?: string };

export function Input({ label, hint, error, type = "text", className = "", ...rest }: Props) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  const note = error ?? hint;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="font-medium">
        {label}
      </label>
      <div className="relative">
        <input
          {...rest}
          id={id}
          type={isPassword && visible ? "text" : type}
          aria-invalid={error ? true : undefined}
          aria-describedby={note ? `${id}-note` : undefined}
          className={`${fieldLook} ${isPassword ? "pr-18" : ""} ${className}`}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setVisible(!visible)}
            aria-label={`${visible ? "Hide" : "Show"}: ${label}`}
            className="absolute top-0.5 right-0.5 h-11 rounded-md px-3.5 font-medium text-brand"
          >
            {visible ? "Hide" : "Show"}
          </button>
        )}
      </div>
      {note && (
        <span id={`${id}-note`} className={`text-sm ${error ? "text-bad-ink" : "text-quiet"}`}>
          {note}
        </span>
      )}
    </div>
  );
}
