import { errorText } from "@whatsapp/api-client";
import { ErrorMessage } from "@whatsapp/ui";
import { useState, type DragEvent } from "react";
import { useUploadContacts, type Import } from "./useImportContacts";

const MAX_BYTES = 10 * 1024 * 1024;

/** What is wrong with the file, before it is sent over a slow connection. */
function problem(file: File): string | null {
  if (!/\.(xlsx|csv)$/i.test(file.name)) return "Choose an Excel file (.xlsx) or a CSV file.";
  return file.size > MAX_BYTES ? "The file can have at most 10 MB." : null;
}

export function FileUpload({ onDone }: { onDone: (upload: Import) => void }) {
  const upload = useUploadContacts(onDone);
  const [wrong, setWrong] = useState<string | null>(null);
  const [isOver, setIsOver] = useState(false);
  const choose = (file: File | undefined) => {
    if (!file || upload.isPending) return;
    setWrong(problem(file));
    upload.reset();
    if (!problem(file)) upload.mutate(file);
  };
  const over = (event: DragEvent, now: boolean) => {
    event.preventDefault();
    setIsOver(now);
  };
  const error = wrong ?? (upload.error && errorText(upload.error));
  return (
    <div className="flex flex-col gap-4">
      <label
        onDragOver={(e) => over(e, true)}
        onDragLeave={(e) => over(e, false)}
        onDrop={(e) => {
          over(e, false);
          choose(e.dataTransfer.files[0]);
        }}
        className={`flex cursor-pointer flex-col items-center gap-3 rounded-[10px] border-2 border-dashed px-6 py-11 text-center focus-within:outline-3 focus-within:outline-ring ${isOver ? "border-brand bg-good" : "border-field bg-ground"}`}
      >
        <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden className="size-8 text-brand">
          <path d="M10 13V4M6.5 7.5L10 4l3.5 3.5M4 13v3h12v-3" />
        </svg>
        <span className="text-[17px] font-semibold">{upload.isPending ? "Uploading…" : "Choose a file, or drop it here"}</span>
        <span className="text-quiet">Excel (.xlsx) or CSV, up to 10 MB and 50,000 rows</span>
        <input
          type="file"
          accept=".xlsx,.csv"
          disabled={upload.isPending}
          className="sr-only"
          onChange={(e) => {
            choose(e.target.files?.[0]);
            e.target.value = ""; // the same file can be chosen again after it was corrected
          }}
        />
      </label>
      {error && <ErrorMessage>{error}</ErrorMessage>}
    </div>
  );
}
