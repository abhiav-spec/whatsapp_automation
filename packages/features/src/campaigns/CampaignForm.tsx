import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Button, Card, ErrorMessage, Facts, Input, Loading, Numbers, Select, showMoney, showNumber } from "@whatsapp/ui";
import { useRef, useState, type FormEvent } from "react";
import { useBlocker } from "react-router";
import { Loaded } from "../shared/Loaded";
import { useChange } from "../shared/useChange";
import { AudiencePicker, NOBODY, type Audience } from "./AudiencePicker";
import { PREVIEW_PROBLEMS } from "./campaignTexts";
import { ConfirmCampaignDialog, TestMessageDialog } from "./CampaignDialogs";
import { MessagePreview } from "./MessagePreview";
import { languageName, useCampaignPreview, useUsableTemplates, type Campaign, type Variables } from "./useCampaigns";
import { VariableFields } from "./VariableFields";

type Saved = { name: string; template_id: string; variables: Variables; audience: Audience };
type Props = { draft?: Campaign; onCreated: (campaign: Schemas["CampaignDto"]) => void };

const start = (draft?: Campaign): Saved => ({
  name: draft?.name ?? "",
  template_id: draft?.template_id ?? "",
  variables: draft?.variables ?? {},
  audience: { ...NOBODY, ...draft?.audience },
});

/** Writes a draft. The customers and the cost are counted for the saved draft, so it is saved first. */
export function CampaignForm({ draft, onCreated }: Props) {
  const templates = useUsableTemplates();
  const [form, setForm] = useState(() => start(draft));
  const [saved, setSaved] = useState(draft && form);
  const [dialog, setDialog] = useState<"test" | "confirm" | null>(null);
  const wasCreated = useRef(false);
  const change = (part: Partial<Saved>) => setForm((now) => ({ ...now, ...part }));
  const isSaved = JSON.stringify(form) === JSON.stringify(saved);
  const preview = useCampaignPreview(draft?.id ?? "", !!draft && isSaved);

  const template = templates.data?.find(({ id }) => id === form.template_id);
  const gaps = template?.variables ?? [];
  const save = useChange(
    (input: Saved) => {
      // Empty gaps are left out. The backend then names them as missing. So are gaps of another template.
      const variables = Object.fromEntries(
        gaps.filter((name) => input.variables[name]?.text.trim()).map((name) => [name, input.variables[name]!]),
      );
      const body = { ...input, variables };
      return draft ? api.patch<Schemas["CampaignDto"]>(`/campaigns/${draft.id}`, body) : api.post<Schemas["CampaignDto"]>("/campaigns", body);
    },
    (campaign, input) => {
      setSaved(input);
      if (draft) return;
      wasCreated.current = true; // this page closes now, and nothing is lost
      onCreated(campaign);
    },
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    save.mutate(form);
  };
  const isChanged = JSON.stringify(form) !== JSON.stringify(saved ?? start());
  useBlocker(({ currentLocation, nextLocation }) => {
    const leaves = isChanged && !wasCreated.current && currentLocation.pathname !== nextLocation.pathname;
    return leaves && !window.confirm("Your changes are not saved. Leave this page?");
  });

  if (templates.isPending) return <Loading />;
  const choices = (templates.data ?? []).map(({ id, name, language }) => [id, `${name} (${languageName(language)})`] as const);
  const isGone = form.template_id && !template;
  return (
    <div className="grid items-start gap-6 xl:grid-cols-[2fr_minmax(20rem,1fr)]">
      <form onSubmit={submit} className="flex min-w-0 flex-col gap-6">
        {templates.error && <ErrorMessage>{errorText(templates.error)}</ErrorMessage>}
        <Card title="1. Message">
          <Input label="Name of the campaign" value={form.name} required maxLength={100} hint="Only your team sees this name." onChange={(e) => change({ name: e.target.value })} />
          <Select
            label="Template"
            required
            value={form.template_id}
            hint={choices.length ? "Only templates that Meta approved." : "There is no template that can be used. An admin can copy them from Meta on the Templates page."}
            onChange={(e) => change({ template_id: e.target.value, variables: {} })}
            options={[["", "Please choose"], ...(isGone ? [[form.template_id, `${draft?.template_name} (cannot be used now)`] as const] : []), ...choices]}
          />
          <VariableFields names={gaps} values={form.variables} onChange={(variables) => change({ variables })} />
        </Card>
        <Card title="2. Customers">
          <AudiencePicker value={form.audience} onChange={(audience) => change({ audience })} />
        </Card>
        {save.error && <ErrorMessage>{errorText(save.error)}</ErrorMessage>}
        <div className="flex items-center gap-4">
          <Button type="submit" look={isSaved ? "plain" : "main"} busy={save.isPending} disabled={isSaved}>
            {isSaved ? "Draft saved" : "Save and check"}
          </Button>
          {!isSaved && <span className="text-quiet">Nothing is sent by saving.</span>}
        </div>
      </form>

      <div className="flex min-w-0 flex-col gap-6 xl:sticky xl:top-6">
        <Card title="What the customer sees">
          <MessagePreview {...template} body={template?.body ?? draft?.body ?? ""} variables={form.variables} />
        </Card>
        <Card title="3. Check and send">
          {!draft || !isSaved ? (
            <p className="text-quiet">Save the draft. Then you see here how many customers get it, and the cost.</p>
          ) : (
            <Loaded from={preview}>
              {(numbers) => (
                <>
                  <PreviewNumbers preview={numbers} />
                  <div className="flex flex-col gap-3">
                    <Button onClick={() => setDialog("test")} disabled={numbers.problems.some((name) => name === "template_problem" || name === "missing_variables")}>
                      Send a test message
                    </Button>
                    <Button look="main" onClick={() => setDialog("confirm")} disabled={!numbers.can_confirm || preview.isFetching}>
                      Confirm and send
                    </Button>
                  </div>
                  {dialog === "confirm" && <ConfirmCampaignDialog id={draft.id} preview={numbers} onClose={() => setDialog(null)} />}
                </>
              )}
            </Loaded>
          )}
        </Card>
        {draft && dialog === "test" && <TestMessageDialog id={draft.id} onClose={() => setDialog(null)} />}
      </div>
    </div>
  );
}

function PreviewNumbers({ preview }: { preview: Schemas["PreviewDto"] }) {
  const { blocked, days_needed } = preview;
  return (
    <>
      <Numbers
        rows={[
          ["will get it", showNumber(preview.eligible)],
          ["estimated cost", showMoney(preview.estimated_cost)],
        ]}
      />
      <Facts
        rows={[
          ["Chosen", showNumber(preview.customers)],
          ["No consent", showNumber(blocked.no_consent)],
          ["Said STOP", showNumber(blocked.opted_out)],
          ["Got enough offers this week", showNumber(blocked.weekly_limit)],
        ]}
      />
      {preview.problems.map((name) => (
        <ErrorMessage key={name}>{PREVIEW_PROBLEMS[name] ?? name}</ErrorMessage>
      ))}
      <p className="text-quiet">
        {days_needed > 1 && `Meta's daily limit spreads the messages over ${showNumber(days_needed)} days. `}
        The cost includes 18% GST.
      </p>
    </>
  );
}
