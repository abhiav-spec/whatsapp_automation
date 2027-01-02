import type { ComponentProps } from "react";
import { Field, fieldLook, type FieldTexts } from "./Field";

export function TextArea({ label, hint, error, ...rest }: ComponentProps<"textarea"> & FieldTexts) {
  return (
    <Field label={label} hint={hint} error={error}>
      {(field) => <textarea rows={4} {...rest} {...field} className={`${fieldLook} py-2.5`} />}
    </Field>
  );
}
