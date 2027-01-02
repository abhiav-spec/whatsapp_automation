import { saveFile } from "@whatsapp/api-client";
import { BackLink, FileUpload, ImportSummary, useFilters } from "@whatsapp/features";
import { Button, Card, Facts, PageHeader } from "@whatsapp/ui";

const EXAMPLE = `name,phone,consent,consent source,consent date,tags
Test Asha,98765 43210,yes,billing form,31/01/2026,VIP; Pune
Test Bala,98765 43211,no,,,
`;

export function ImportContactsPage() {
  const { filters, change } = useFilters("upload"); // in the address, so a reload does not lose the result
  return (
    <>
      <PageHeader back={<BackLink to="/customers">Customers</BackLink>} title="Upload customers" text="Add many customers at once from Excel or CSV.">
        <Button onClick={() => saveFile(new Blob([EXAMPLE], { type: "text/csv" }), "example-customers.csv")}>Download an example file</Button>
      </PageHeader>
      <div className="grid items-start gap-6 xl:grid-cols-[5fr_3fr]">
        <div className="flex min-w-0 flex-col gap-6">
          <Card title="New upload">
            <FileUpload onDone={({ id }) => change({ upload: id })} />
          </Card>
          {filters.upload && <ImportSummary key={filters.upload} id={filters.upload} />}
        </div>
        <div className="flex min-w-0 flex-col gap-6">
          <Card title="Columns in the file">
            <Facts
              rows={[
                ["name", "Can be empty"],
                ["phone", "Needed"],
                ["consent", "yes or no"],
                ["consent source", "Needed when yes"],
                ["consent date", "Needed when yes, like 31/01/2026"],
                ["tags", "Can be empty"],
              ]}
            />
            <p className="text-quiet">Consent source is one of: billing form, signed form, website, shop visit, phone call.</p>
          </Card>
          <Card title="About consent">
            <p className="text-quiet">Write yes only if the customer really agreed. A file never undoes a STOP.</p>
          </Card>
        </div>
      </div>
    </>
  );
}
