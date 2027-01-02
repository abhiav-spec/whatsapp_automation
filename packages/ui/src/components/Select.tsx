import type { ComponentProps } from "react";
import { Field, fieldLook, type FieldTexts } from "./Field";

export type Options = readonly (readonly [value: string | number, text: string])[];
type Props = Omit<ComponentProps<"select">, "children"> & FieldTexts & { options: Options };

export function Select({ label, hint, error, options, className = "min-w-44", ...rest }: Props) {
  return (
    <Field label={label} hint={hint} error={error} className={className}>
      {(field) => (
        <select {...rest} {...field} className={`${fieldLook} min-h-11`}>
          {options.map(([value, text]) => (
            <option key={value} value={value}>
              {text}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}
