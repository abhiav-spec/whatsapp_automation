import { useState, type ComponentProps } from "react";
import { Field, fieldLook, type FieldTexts } from "./Field";

type Props = ComponentProps<"input"> & FieldTexts & { boxClassName?: string };

export function Input({ label, hint, error, type = "text", className = "", boxClassName, ...rest }: Props) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  return (
    <Field label={label} hint={hint} error={error} className={boxClassName}>
      {(field) => (
        <div className="relative">
          <input
            {...rest}
            {...field}
            type={isPassword && visible ? "text" : type}
            className={`${fieldLook} min-h-11 read-only:bg-head ${isPassword ? "pr-18" : ""} ${className}`}
          />
          {isPassword && (
            <button
              type="button"
              onClick={() => setVisible(!visible)}
              aria-label={`${visible ? "Hide" : "Show"}: ${label}`}
              className="absolute inset-y-0.5 right-0.5 rounded-md px-3.5 font-medium text-brand"
            >
              {visible ? "Hide" : "Show"}
            </button>
          )}
        </div>
      )}
    </Field>
  );
}
