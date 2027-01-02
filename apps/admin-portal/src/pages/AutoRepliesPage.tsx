import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { LANGUAGES, Loaded, useChange } from "@whatsapp/features";
import { Button, Card, EmptyState, ErrorMessage, Input, PageHeader, Select, StatusBadge, Table, TextArea, type Column } from "@whatsapp/ui";
import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

type Rule = Schemas["RuleDto"];
type Action = Rule["action"];

const ACTIONS: Record<Action, string> = {
  reply_interested: "Answer, and mark as interested",
  reply: "Answer",
  handover: "Answer, and open a follow-up",
  menu: "Send the menu when nothing else fits",
  opt_out: "No more offers (STOP)",
};
const LANGUAGE_CHOICES = Object.entries(LANGUAGES);

export function AutoRepliesPage() {
  const rules = useQuery({ queryKey: ["auto-replies"], queryFn: () => api.get<Rule[]>("/auto-replies") });
  const [chosen, setChosen] = useState<string | null>(null); // the ID of a rule, or "new"
  const columns: Column<Rule>[] = [
    {
      title: "Name",
      cell: ({ id, name }) => (
        <button type="button" aria-pressed={id === chosen} onClick={() => setChosen(id)} className="text-left font-semibold text-brand hover:underline aria-pressed:underline">
          {name}
        </button>
      ),
    },
    { title: "Customer writes", cell: ({ keywords, action }) => (action === "menu" ? "Nothing else fits" : keywords.join(", ")) },
    { title: "What happens", cell: ({ action }) => ACTIONS[action] },
    {
      title: "On",
      cell: ({ action, is_active }) => (
        <StatusBadge tone={is_active && action !== "opt_out" ? "good" : "calm"}>{action === "opt_out" ? "Always on" : is_active ? "On" : "Off"}</StatusBadge>
      ),
    },
  ];
  return (
    <>
      <PageHeader title="Automatic replies" text="When a customer writes one of these words, this answer goes out by itself.">
        <Button look="main" onClick={() => setChosen("new")}>
          Add a reply
        </Button>
      </PageHeader>
      <Loaded from={rules}>
        {(all) => {
          const rule = all.find(({ id }) => id === chosen);
          const isOpen = chosen === "new" || rule;
          return (
            <div className={`grid items-start gap-6 ${isOpen ? "2xl:grid-cols-[2fr_minmax(22rem,1fr)]" : ""}`}>
              {isOpen && (
                <div className="min-w-0 2xl:order-last">
                  <RuleForm key={chosen} rule={rule} onSaved={({ id }) => setChosen(id)} onClose={() => setChosen(null)} />
                </div>
              )}
              <div className="flex min-w-0 flex-col gap-6">
                {all.length ? <Table label="Automatic replies" columns={columns} rows={all} rowKey={({ id }) => id} /> : <EmptyState title="There are no automatic replies yet." />}
                <p className="text-quiet">
                  A customer who writes STOP never gets offers again, also without a reply here. Each customer gets at most 5 automatic answers in an hour. While a follow-up is open, the software stays quiet.
                </p>
              </div>
            </div>
          );
        }}
      </Loaded>
    </>
  );
}

type FormProps = { rule?: Rule; onSaved: (rule: Rule) => void; onClose: () => void };

function RuleForm({ rule, onSaved, onClose }: FormProps) {
  const [action, setAction] = useState<Action>(rule?.action ?? "reply_interested");
  const save = useChange(
    (input: Schemas["UpdateRuleInput"]) =>
      rule ? api.patch<Rule>(`/auto-replies/${rule.id}`, input) : api.post<Rule>("/auto-replies", { ...input, action }),
    onSaved,
  );
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name) ?? "").trim();
    save.mutate({
      name: text("name"),
      language: text("language") as "en" | "hi",
      reply_text: text("reply"),
      keywords: text("words").split(/[,\n]/).map((word) => word.trim()).filter(Boolean),
    });
  };
  return (
    <Card title={rule ? `Change “${rule.name}”` : "New reply"}>
      <form onSubmit={submit} onChange={save.reset} className="flex flex-col gap-4">
        <Input label="Name" name="name" required maxLength={100} autoFocus defaultValue={rule?.name} hint="Only your team sees it." />
        <div className="grid gap-4 sm:grid-cols-2">
          <Select
            label="What happens"
            value={action}
            disabled={!!rule}
            hint={rule && "For something else, add a new reply."}
            onChange={(e) => setAction(e.target.value as Action)}
            options={Object.entries(ACTIONS)}
          />
          <Select label="Language" name="language" defaultValue={rule?.language ?? "en"} options={LANGUAGE_CHOICES} />
        </div>
        {action !== "menu" && <Input label="Words" name="words" required defaultValue={rule?.keywords.join(", ")} placeholder="price, price list, rate" hint="Put a comma between the words. At most 20." />}
        <TextArea label="Answer" name="reply" required rows={6} maxLength={4096} defaultValue={rule?.reply_text} />
        {save.error && <ErrorMessage>{errorText(save.error)}</ErrorMessage>}
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" look="main" busy={save.isPending}>
            Save
          </Button>
          {rule && rule.action !== "opt_out" && (
            <Button disabled={save.isPending} onClick={() => save.mutate({ is_active: !rule.is_active })}>
              {rule.is_active ? "Switch off" : "Switch on"}
            </Button>
          )}
          <Button onClick={onClose}>Close</Button>
          <span role="status">{save.isSuccess && "Saved."}</span>
        </div>
      </form>
    </Card>
  );
}
