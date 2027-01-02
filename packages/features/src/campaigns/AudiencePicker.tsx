import type { Schemas } from "@whatsapp/api-client";
import { Choice, Select } from "@whatsapp/ui";
import { TagPicker } from "../contacts/TagPicker";
import { useTags } from "../contacts/useContacts";

export type Audience = Required<Schemas["Audience"]>;
export const NOBODY: Audience = { all_customers: false, tag_ids: [], match: "any" };

export function AudiencePicker({ value, onChange }: { value: Audience; onChange: (audience: Audience) => void }) {
  const isAll = value.all_customers;
  return (
    <div className="flex flex-col gap-4">
      <Choice type="radio" name="audience" checked={!isAll} onChange={() => onChange({ ...value, all_customers: false })} text="Customers with these tags" hint="Choose one or more tags." />
      {!isAll && (
        <div className="flex flex-col gap-4 pl-8">
          <TagPicker chosen={value.tag_ids} onChange={(tag_ids) => onChange({ ...value, tag_ids })} />
          {value.tag_ids.length > 1 && (
            <Select
              label="Customers need"
              className="max-w-xs"
              value={value.match}
              onChange={(e) => onChange({ ...value, match: e.target.value as Audience["match"] })}
              options={[
                ["any", "Any of these tags"],
                ["all", "All of these tags"],
              ]}
            />
          )}
        </div>
      )}
      <Choice type="radio" name="audience" checked={isAll} onChange={() => onChange({ ...NOBODY, all_customers: true })} text="All customers" hint="Everybody who agreed to offers." />
    </div>
  );
}

/** The chosen customers in words. */
export function AudienceText({ audience }: { audience: Schemas["Audience"] }) {
  const { data: tags = [] } = useTags();
  if (audience.all_customers) return "All customers who agreed";
  const names = (audience.tag_ids ?? []).map((id) => tags.find((tag) => tag.id === id)?.name ?? "…");
  return names.length ? `Tags ${names.join(audience.match === "all" ? " and " : " or ")}` : "Nobody yet";
}
