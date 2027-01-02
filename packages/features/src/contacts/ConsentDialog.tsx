import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Dialog, Input, Select, TextArea, fromTimeField, toTimeField } from "@whatsapp/ui";
import { useState } from "react";
import { useChange } from "../shared/useChange";

export const SOURCES: Record<string, string> = {
  billing_form: "Billing form",
  signed_form: "Signed form",
  website: "Website",
  shop_visit: "Visit in the shop",
  phone_call: "Phone call",
  other: "Something else",
};
const KINDS = {
  consent: { title: "Save consent", how: "How did the customer agree?", look: "main", note: "Proof" },
  "opt-out": { title: "Save a STOP", how: "How did the customer tell you?", look: "danger", note: "Note" },
  "reverse-opt-out": { title: "Undo the STOP", how: "How did the customer agree again?", look: "danger", note: "Why do you undo the STOP?" },
} as const;
const TEXTS = {
  consent: "Save this only if the customer really agreed to get offers on WhatsApp.",
  "opt-out": "The customer gets no more offers. Only an admin can undo this.",
  "reverse-opt-out": "Do this only if the customer agreed again after the STOP. Both stay in the history.",
};

export type ConsentKind = keyof typeof KINDS;
type Props = { contactId: string; kind: ConsentKind; onClose: () => void };

export function ConsentDialog({ contactId, kind, onClose }: Props) {
  const { title, how, look, note } = KINDS[kind];
  const [now] = useState(() => toTimeField(new Date()));
  const [source, setSource] = useState("");
  const needsNote = kind === "reverse-opt-out" || source === "other";
  const save = useChange(
    (input: Schemas["RecordConsentInput"]) => api.post(`/contacts/${contactId}/${kind}`, input),
    onClose,
  );
  const run = (form: FormData) => {
    const time = String(form.get("time"));
    save.mutate({
      source: source as Schemas["ConsentSource"],
      occurred_at: time === now ? null : fromTimeField(time), // unchanged means this very second
      proof_note: String(form.get("note")).trim() || null,
    });
  };
  return (
    <Dialog title={title} action={{ text: title, look, run }} busy={save.isPending} error={save.error && errorText(save.error)} onClose={onClose}>
      <p className="text-quiet">{TEXTS[kind]}</p>
      <Select label={how} required value={source} onChange={(e) => setSource(e.target.value)} options={[["", "Please choose"], ...Object.entries(SOURCES)]} />
      <Input label="When?" name="time" type="datetime-local" required defaultValue={now} max={now} min="2000-01-02T00:00" />
      <TextArea
        label={needsNote ? note : `${note} (not needed)`}
        name="note"
        rows={2}
        maxLength={500}
        required={needsNote}
        hint="For example: bill 1042. Do not write a name or phone number here."
      />
    </Dialog>
  );
}
