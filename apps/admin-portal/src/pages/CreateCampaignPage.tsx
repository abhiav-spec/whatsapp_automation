import { BackLink, CampaignForm } from "@whatsapp/features";
import { PageHeader } from "@whatsapp/ui";
import { useNavigate } from "react-router";

export function CreateCampaignPage() {
  const navigate = useNavigate();
  return (
    <>
      <PageHeader back={<BackLink to="/campaigns">Campaigns</BackLink>} title="New campaign" text="Choose the message and the customers. Nothing is sent before you confirm." />
      <CampaignForm onCreated={({ id }) => void navigate(`/campaigns/${id}`, { replace: true })} />
    </>
  );
}
