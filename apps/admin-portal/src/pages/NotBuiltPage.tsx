import { EmptyState, PageHeader } from "@whatsapp/ui";

/** Keeps the menu complete while the portal is being built. */
export function NotBuiltPage({ title }: { title: string }) {
  return (
    <>
      <PageHeader title={title} />
      <EmptyState title="This page is not built yet." />
    </>
  );
}
