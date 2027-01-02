import { Button, EmptyState } from "@whatsapp/ui";

/** After a fault in a page, or when a new version of the portal replaced the files of this one. */
export function ErrorPage() {
  return (
    <div className="mx-auto max-w-lg px-6 py-24">
      <EmptyState title="Something went wrong on this page.">
        <Button look="main" onClick={() => window.location.reload()}>
          Load it again
        </Button>
      </EmptyState>
    </div>
  );
}
