import { api, errorText } from "@whatsapp/api-client";
import { BackLink, ConsentBadge, ConsentDialog, ConsentHistory, ContactForm, Loaded, useChange, useContact, useIsAdmin, type ConsentKind, type ContactDetails } from "../index";
import { Button, Card, Dialog, Facts, PageHeader, showDay, showPhone } from "@whatsapp/ui";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

const EXPLAINED = {
  granted: "This customer can get campaigns. Save a STOP as soon as the customer asks for it, also by phone.",
  none: "This customer gets no campaigns until you save how he or she agreed.",
  opted_out: "This customer gets no campaigns. Undo the STOP only if the customer agreed again.",
};
const STOP_FOR_STAFF = "This customer gets no campaigns. If the customer agreed again, ask an admin to undo the STOP.";

export function ContactDetailPage() {
  const { id = "" } = useParams();
  return <Loaded from={useContact(id)}>{(contact) => <Details key={contact.id} contact={contact} />}</Loaded>;
}

function Details({ contact }: { contact: ContactDetails }) {
  const [dialog, setDialog] = useState<ConsentKind | "erase" | null>(null);
  const isAdmin = useIsAdmin();
  const navigate = useNavigate();
  const close = () => setDialog(null);
  const { consent_status: status } = contact;
  return (
    <>
      <PageHeader back={<BackLink to="/customers">Customers</BackLink>} title={contact.name ?? "No name"} text={`${showPhone(contact.phone)}. Added on ${showDay(contact.created_at)}.`}>
        {status !== "opted_out" && (
          <Button look="danger" onClick={() => setDialog("opt-out")}>
            Save a STOP
          </Button>
        )}
      </PageHeader>
      <div className="grid items-start gap-6 xl:grid-cols-[5fr_3fr]">
        <div className="flex min-w-0 flex-col gap-6">
          <Card title="Details">
            <ContactForm contact={contact} />
          </Card>
          <Card title="When and how this customer agreed">
            <ConsentHistory events={contact.consent_history} />
          </Card>
        </div>
        <div className="flex min-w-0 flex-col gap-6">
          <Card title="Offers" action={<ConsentBadge status={status} />}>
            <p className="text-quiet">{!isAdmin && status === "opted_out" ? STOP_FOR_STAFF : EXPLAINED[status]}</p>
            {contact.last_interested_at && <Facts rows={[["Last asked about an offer", showDay(contact.last_interested_at)]]} />}
            {status === "opted_out" ? (
              isAdmin && <Button onClick={() => setDialog("reverse-opt-out")}>Undo the STOP</Button>
            ) : (
              <Button look={status === "none" ? "main" : "plain"} onClick={() => setDialog("consent")}>
                {status === "none" ? "Save consent" : "Save consent again"}
              </Button>
            )}
          </Card>
          {isAdmin && (
            <Card title="Erase personal data">
              <p className="text-quiet">Deletes the name, number and messages for good. This cannot be undone.</p>
              <Button look="danger" onClick={() => setDialog("erase")}>
                Erase this customer
              </Button>
            </Card>
          )}
        </div>
      </div>
      {dialog === "erase" ? (
        <EraseDialog contact={contact} onClose={close} onDone={() => void navigate("/customers", { replace: true })} />
      ) : (
        dialog && <ConsentDialog contactId={contact.id} kind={dialog} onClose={close} />
      )}
    </>
  );
}

function EraseDialog({ contact, onClose, onDone }: { contact: ContactDetails; onClose: () => void; onDone: () => void }) {
  const erase = useChange(() => api.delete(`/contacts/${contact.id}`), onDone);
  return (
    <Dialog
      title={`Erase ${contact.name ?? "this customer"}?`}
      action={{ text: "Erase for good", look: "danger", run: () => erase.mutate() }}
      busy={erase.isPending}
      error={erase.error && errorText(erase.error)}
      onClose={onClose}
    >
      <p>
        The name, the number {showPhone(contact.phone)} and all messages are deleted. Nobody can bring them back. A STOP is still remembered, so the number gets no offers if it is added again.
      </p>
    </Dialog>
  );
}
