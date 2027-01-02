import { api, errorText } from "@whatsapp/api-client";
import { Button, Card, ErrorMessage, Numbers, StatusBadge, showNumber, showTime } from "@whatsapp/ui";
import { useMutation } from "@tanstack/react-query";
import { Loaded } from "../shared/Loaded";
import { TextLink } from "../shared/links";
import { useImport } from "./useImportContacts";

const STATUSES = { processing: ["Reading the rows…", "wait"], completed: ["Finished", "good"], failed: ["Stopped", "bad"] } as const;

export function ImportSummary({ id }: { id: string }) {
  const rejected = useMutation({ mutationFn: () => api.download(`/imports/${id}/rejections`, "rejected-rows.csv") });
  return (
    <Card title="Result of your upload">
      <Loaded from={useImport(id)}>
        {(upload) => (
          <>
            <div role="status" className="flex flex-wrap items-center gap-3">
              <span className="font-semibold break-all">{upload.file_name}</span>
              <StatusBadge tone={STATUSES[upload.status][1]}>{STATUSES[upload.status][0]}</StatusBadge>
              <span className="text-quiet">{showTime(upload.created_at)}</span>
            </div>
            {upload.error && <ErrorMessage>{upload.error}</ErrorMessage>}
            {upload.status === "completed" && (
              <>
                <Numbers
                  rows={[
                    ["Rows", showNumber(upload.total_rows)],
                    ["Added", showNumber(upload.added_rows)],
                    ["Merged", showNumber(upload.merged_rows)],
                    ["Rejected", showNumber(upload.rejected_rows)],
                  ]}
                />
                <p className="text-quiet">Merged means the number was saved already. Name and tags were completed.</p>
                <div className="flex flex-wrap items-center gap-5">
                  {upload.rejected_rows > 0 && (
                    <Button busy={rejected.isPending} onClick={() => rejected.mutate()}>
                      Download the rejected rows
                    </Button>
                  )}
                  <TextLink to="/customers">See customers</TextLink>
                </div>
                {rejected.error && <ErrorMessage>{errorText(rejected.error)}</ErrorMessage>}
              </>
            )}
          </>
        )}
      </Loaded>
    </Card>
  );
}
