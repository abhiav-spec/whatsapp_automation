import { Input, Select } from "@whatsapp/ui";
import type { Variables } from "./useCampaigns";

type Props = { names: string[]; values: Variables; onChange: (values: Variables) => void };

/** What fills the gaps of the template, such as {{1}}. */
export function VariableFields({ names, values, onChange }: Props) {
  return names.map((name) => {
    const value = values[name] ?? { use: "text", text: "" };
    const change = (part: Partial<typeof value>) => onChange({ ...values, [name]: { ...value, ...part } });
    const isName = value.use === "customer_name";
    return (
      <div key={name} className="grid gap-4 sm:grid-cols-2">
        <Select
          label={`Gap {{${name}}}`}
          value={value.use}
          onChange={(e) => change({ use: e.target.value as typeof value.use })}
          options={[
            ["text", "A fixed text"],
            ["customer_name", "Name of the customer"],
          ]}
        />
        <Input
          label={isName ? `If there is no name, for {{${name}}}` : `Text for {{${name}}}`}
          value={value.text}
          maxLength={200}
          placeholder={isName ? "friend" : "10 January"}
          onChange={(e) => change({ text: e.target.value })}
        />
      </div>
    );
  });
}
