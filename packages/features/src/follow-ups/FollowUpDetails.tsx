import { api, errorText } from "@whatsapp/api-client";
import { Button, Card, ErrorMessage, Facts, TextArea, showPhone, showTime } from "@whatsapp/ui";
import type { FormEvent, ReactNode } from "react";
import { ConsentBadge } from "../contacts/ConsentBadge";
import { TextLink } from "../shared/links";
import { useChange } from "../shared/useChange";
import { REASONS, customerName, type FollowUp } from "./useFollowUps";

const KINDS: Record<string, string> = { image: "a picture", audio: "a voice message", video: "a video", document: "a file", location: "a place", contacts: "a contact", order: "an order" };

/** Use it with a key, so that a half-written note never goes to the next customer. */
export function FollowUpDetails({ item, onClosed }: { item: FollowUp; onClosed: () => void }) {
  const close = useChange((note: string) => api.post(`/follow-ups/${item.id}/close`, { note }), onClosed);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    close.mutate(String(new FormData(event.currentTarget).get("note")));
  };
  const phone = item.customer_phone;
  return (
    <Card title={customerName(item)} action={<TextLink to={`/customers/${item.contact_id}`}>Open customer</TextLink>}>
      <Facts
        rows={[
          ["Phone", phone ? <a href={`tel:+${phone}`} className="text-brand underline">{showPhone(phone)}</a> : "Not known"],
          ["Reason", REASONS[item.reason] ?? item.reason],
          ["For", item.assigned_to_name ?? "Nobody yet"],
          ["Offers", <ConsentBadge status={item.consent_status} />],
        ]}
      />
      {item.reason === "may_be_stop" && item.status === "open" && (
        <p className="rounded-lg bg-warn px-4 py-3 text-warn-ink">
          Ask if the customer wants no more offers. If yes, open the customer and save a STOP. Closing this does not do it.
        </p>
      )}
      {item.messages.length > 0 && (
        // Like a chat: the newest is at the bottom, and the box starts there.
        <div tabIndex={0} role="region" aria-label="Messages" className="flex max-h-96 flex-col-reverse overflow-y-auto rounded-[10px] bg-head px-4 py-5">
          <ol className="flex flex-col gap-2.5">
          {item.messages.toReversed().map(({ type, text, received_at, our_reply }) => (
            <li key={received_at} className="flex flex-col gap-2.5">
              <Bubble>
                {text ?? `Sent ${KINDS[type] ?? "a message we cannot show"}`}
                <span className="block text-right text-[13px] text-quiet">{showTime(received_at)}</span>
              </Bubble>
              {our_reply && <Bubble isOurs>{our_reply}</Bubble>}
            </li>
          ))}
          </ol>
        </div>
      )}
      {item.status === "closed" ? (
        <Facts
          rows={[
            ["Note", item.note],
            ["Closed", showTime(item.closed_at)],
          ]}
        />
      ) : (
        <form onSubmit={submit} className="flex flex-col items-start gap-4 *:w-full">
          <TextArea
            label="What did you agree with the customer?"
            name="note"
            required
            maxLength={500}
            placeholder="For example: wants 2 pieces, comes on Sunday"
            hint="Needed. Automatic replies start again after you close."
          />
          {close.error && <ErrorMessage>{errorText(close.error)}</ErrorMessage>}
          <Button type="submit" look="main" busy={close.isPending} className="w-auto!">
            Close follow-up
          </Button>
        </form>
      )}
    </Card>
  );
}

const Bubble = ({ isOurs = false, children }: { isOurs?: boolean; children: ReactNode }) => (
  <div className={`max-w-[85%] rounded-xl px-3.5 py-2.5 break-words whitespace-pre-wrap ${isOurs ? "self-end rounded-br-sm bg-good" : "self-start rounded-bl-sm border border-line bg-white"}`}>
    <span className="sr-only">{isOurs ? "We: " : "Customer: "}</span>
    {children}
  </div>
);
