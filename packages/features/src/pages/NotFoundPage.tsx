import { EmptyState, buttonLook } from "@whatsapp/ui";
import { Link } from "react-router";

export function NotFoundPage() {
  return (
    <EmptyState title="This page does not exist.">
      <Link to="/" className={buttonLook()}>
        Open the dashboard
      </Link>
    </EmptyState>
  );
}
