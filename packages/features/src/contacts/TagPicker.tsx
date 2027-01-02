import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Button, Choice, ErrorMessage, Input } from "@whatsapp/ui";
import { useState } from "react";
import { Loaded } from "../shared/Loaded";
import { useChange } from "../shared/useChange";
import { useTags } from "./useContacts";

type Props = { chosen: string[]; onChange: (ids: string[]) => void; canCreate?: boolean };

export function TagPicker({ chosen, onChange, canCreate = false }: Props) {
  const tags = useTags();
  const [name, setName] = useState("");
  const create = useChange(
    () => api.post<Schemas["TagDto"]>("/tags", { name }),
    (tag) => {
      setName("");
      onChange([...chosen, tag.id]);
    },
  );
  const add = () => name.trim() && create.mutate();
  const toggle = (id: string) => onChange(chosen.includes(id) ? chosen.filter((one) => one !== id) : [...chosen, id]);
  return (
    <fieldset className="flex min-w-0 flex-col gap-3">
      <legend className="mb-1.5 font-medium">Tags</legend>
      <Loaded from={tags}>
        {(all) => (
          <div className="flex max-h-52 flex-wrap gap-x-6 gap-y-1 overflow-y-auto">
            {all.map(({ id, name: text }) => (
              <Choice key={id} type="checkbox" text={text} checked={chosen.includes(id)} onChange={() => toggle(id)} />
            ))}
            {!all.length && <span className="text-quiet">There are no tags yet.</span>}
          </div>
        )}
      </Loaded>
      {canCreate && (
        <div className="flex items-end gap-3">
          <Input
            label="New tag"
            value={name}
            maxLength={50}
            placeholder="For example: VIP"
            boxClassName="flex-1"
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key !== "Enter") return;
              e.preventDefault(); // do not send the form around it
              add();
            }}
          />
          <Button onClick={add} busy={create.isPending}>
            Add tag
          </Button>
        </div>
      )}
      {create.error && <ErrorMessage>{errorText(create.error)}</ErrorMessage>}
    </fieldset>
  );
}
