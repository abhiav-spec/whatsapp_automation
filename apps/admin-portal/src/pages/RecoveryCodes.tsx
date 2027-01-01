import { AuthLayout } from "@whatsapp/features";
import { Button } from "@whatsapp/ui";
import { useState } from "react";

/** The codes are shown only now. The backend keeps only their hashes. */
export function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const [isSaved, setIsSaved] = useState(false);
  const [copied, setCopied] = useState("");
  const copy = () =>
    navigator.clipboard.writeText(codes.join("\n")).then(
      () => setCopied("Copied."),
      () => setCopied("Your browser does not allow copying. Write the codes down."),
    );
  return (
    <AuthLayout title="Save your recovery codes" text="If you lose your phone, one of these codes lets you log in. Each code works once. You see them only now.">
      <ol className="grid gap-x-3 gap-y-2.5 rounded-xl border border-line bg-ground px-4 py-4.5 text-sm font-medium whitespace-nowrap tabular-nums sm:grid-cols-2">
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ol>
      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={() => void copy()}>Copy all</Button>
        <Button onClick={() => window.print()}>Print</Button>
        <span role="status">{copied}</span>
      </div>
      <label className="flex items-start gap-2.5 text-base">
        <input type="checkbox" checked={isSaved} onChange={(e) => setIsSaved(e.target.checked)} className="mt-0.5 size-5.5 flex-none accent-brand" />
        I saved these codes in a safe place, away from my phone.
      </label>
      <Button look="main" disabled={!isSaved} onClick={onDone} className="min-h-12 text-base">
        Open the Admin portal
      </Button>
    </AuthLayout>
  );
}
