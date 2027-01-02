import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Choice, Dialog, Input, Numbers, fromTimeField, showMoney, showNumber, toTimeField } from "@whatsapp/ui";
import { useState } from "react";
import { useChange } from "../shared/useChange";

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

type Props = { id: string; onClose: () => void };

/** The last question before customers get a message. */
export function ConfirmCampaignDialog({ id, preview, onClose }: Props & { preview: Schemas["PreviewDto"] }) {
  const [isLater, setIsLater] = useState(false);
  const [now] = useState(Date.now);
  const confirm = useChange(
    (scheduled_at: string | null) => api.post<Schemas["CampaignDto"]>(`/campaigns/${id}/confirm`, { scheduled_at }),
    onClose,
  );
  const run = (form: FormData) => confirm.mutate(isLater ? fromTimeField(String(form.get("time"))) : null);
  return (
    <Dialog
      title="Send this campaign?"
      action={{ text: isLater ? "Plan it" : "Send now", run }}
      busy={confirm.isPending}
      error={confirm.error && errorText(confirm.error)}
      onClose={onClose}
    >
      <Numbers
        rows={[
          ["customers", showNumber(preview.eligible)],
          ["estimated cost", showMoney(preview.estimated_cost)],
        ]}
      />
      <Choice type="radio" name="when" checked={!isLater} onChange={() => setIsLater(false)} text="Send now" hint="Starts when you confirm." />
      <Choice type="radio" name="when" checked={isLater} onChange={() => setIsLater(true)} text="Send later" hint="Choose a day and time in Indian time." />
      {isLater && (
        <Input label="Day and time" name="time" type="datetime-local" required min={toTimeField(new Date(now + MINUTE))} max={toTimeField(new Date(now + 90 * DAY - MINUTE))} />
      )}
      <p className="text-quiet">A message that is already sent cannot be called back.</p>
    </Dialog>
  );
}

export function TestMessageDialog({ id, onClose }: Props) {
  const test = useChange((phone: string) => api.post(`/campaigns/${id}/test`, { phone }));
  return (
    <Dialog
      title="Send a test message"
      action={test.isSuccess ? undefined : { text: "Send test", run: (form) => test.mutate(String(form.get("phone"))) }}
      busy={test.isPending}
      error={test.error && errorText(test.error)}
      closeText={test.isSuccess ? "Close" : "Cancel"}
      onClose={onClose}
    >
      {test.isSuccess ? (
        <p role="status">The test message is on its way. Look at the phone in a moment.</p>
      ) : (
        <Input label="Phone" name="phone" type="tel" required maxLength={40} placeholder="98765 43210" hint="Your own number. It must be saved as a customer who agreed." />
      )}
    </Dialog>
  );
}

const ACTIONS = {
  pause: ["Pause this campaign?", "Pause", "Messages that still wait are not sent until you go on.", "main"],
  resume: ["Go on with this campaign?", "Go on", "The messages that still wait are sent now.", "main"],
  cancel: ["Cancel this campaign?", "Cancel for good", "Messages that still wait are never sent. This cannot be undone.", "danger"],
  approve: ["Approve this campaign?", "Approve", "It starts at its time, or now if there is no time.", "main"],
} as const;
export type CampaignAction = keyof typeof ACTIONS;

export function CampaignActionDialog({ id, action, onClose }: Props & { action: CampaignAction }) {
  const [title, button, text, look] = ACTIONS[action];
  const change = useChange(() => api.post(`/campaigns/${id}/${action}`), onClose);
  return (
    <Dialog title={title} action={{ text: button, look, run: () => change.mutate() }} busy={change.isPending} error={change.error && errorText(change.error)} closeText="Back" onClose={onClose}>
      <p>{text}</p>
    </Dialog>
  );
}
