import { errorText } from "@whatsapp/api-client";
import { Button, ErrorMessage, Loading } from "@whatsapp/ui";
import { Navigate, Outlet, useLocation } from "react-router";
import { useSession } from "./useCurrentUser";

type Props = { for: "everybody_logged_in" | "ready_users" | "visitors" };

/** Sends people to the right page. What they may really do is decided by the backend. */
export function ProtectedRoute({ for: who }: Props) {
  const { data: session, isPending, error, refetch } = useSession();
  const { pathname, state } = useLocation();
  if (isPending) return <Centered children={<Loading />} />;
  if (error)
    return (
      <Centered>
        <ErrorMessage>{errorText(error)}</ErrorMessage>
        <Button onClick={() => void refetch()}>Try again</Button>
      </Centered>
    );
  if (who === "visitors") return session ? <Navigate to={wantedPage(state)} replace /> : <Outlet />;
  if (!session) return <Navigate to="/login" replace state={who === "ready_users" ? { from: pathname } : null} />;
  if (who === "ready_users" && session.must_change_password) return <Navigate to="/change-password" replace />;
  return <Outlet />;
}

/** The page somebody wanted before the login. It is only a path of this portal. */
function wantedPage(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from;
  return typeof from === "string" && /^\/(?!\/)/.test(from) ? from : "/";
}

function Centered({ children }: { children: React.ReactNode }) {
  return <div className="mx-auto flex max-w-md flex-col gap-4 px-6 py-24">{children}</div>;
}
