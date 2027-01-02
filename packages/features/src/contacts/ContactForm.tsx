import { ApiError, errorText } from "@whatsapp/api-client";
import { Button, Dialog, ErrorMessage, Input, showPhone } from "@whatsapp/ui";
import { useState, type FormEvent } from "react";
import { TagPicker } from "./TagPicker";
import { useCreateContact, useUpdateContact, type Contact, type ContactDetails } from "./useContacts";

export function CreateContactDialog({ onClose, onDone }: { onClose: () => void; onDone: (contact: Contact) => void }) {
  const [tags, setTags] = useState<string[]>([]);
  const create = useCreateContact(onDone);
  const { error } = create;
  const phoneError = error instanceof ApiError && error.fields.phone ? "Enter an Indian mobile number with 10 digits." : undefined;
  const run = (form: FormData) =>
    create.mutate({ phone: String(form.get("phone")), name: String(form.get("name")).trim() || null, tag_ids: tags });
  return (
    <Dialog title="Add customer" action={{ text: "Add customer", run }} busy={create.isPending} error={error && !phoneError ? errorText(error) : null} onClose={onClose}>
      <Input label="Phone" name="phone" type="tel" required maxLength={40} placeholder="98765 43210" error={phoneError} onChange={create.reset} />
      <Input label="Name (not needed)" name="name" maxLength={100} />
      <TagPicker chosen={tags} onChange={setTags} canCreate />
      <p className="text-quiet">Next, you save if and how the customer agreed to get offers.</p>
    </Dialog>
  );
}

export function ContactForm({ contact }: { contact: ContactDetails }) {
  const [tags, setTags] = useState(contact.tags.map(({ id }) => id));
  const save = useUpdateContact(contact.id);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    save.mutate({ name: String(new FormData(event.currentTarget).get("name")).trim() || null, tag_ids: tags });
  };
  return (
    <form onSubmit={submit} onChange={save.reset} className="flex flex-col gap-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <Input label="Name" name="name" maxLength={100} defaultValue={contact.name ?? ""} />
        <Input label="Phone" value={showPhone(contact.phone)} readOnly hint="The number cannot be changed." />
      </div>
      <TagPicker chosen={tags} onChange={setTags} canCreate />
      {save.error && <ErrorMessage>{errorText(save.error)}</ErrorMessage>}
      <div className="flex items-center gap-4">
        <Button type="submit" look="main" busy={save.isPending}>
          Save changes
        </Button>
        <span role="status">{save.isSuccess && "Saved."}</span>
      </div>
    </form>
  );
}
