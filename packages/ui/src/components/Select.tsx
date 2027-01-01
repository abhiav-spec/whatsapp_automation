import { useId, type ComponentProps } from "react";

type Props = Omit<ComponentProps<"select">, "children"> & {
  label: string;
  options: readonly (readonly [value: string | number, text: string])[];
};

export function Select({ label, options, ...rest }: Props) {
  const id = useId();
  return (
    <div className="flex min-w-44 flex-col gap-1.5">
      <label htmlFor={id} className="font-medium">
        {label}
      </label>
      <select {...rest} id={id} className="min-h-11 w-full rounded-lg border border-field bg-white px-3">
        {options.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </div>
  );
}
