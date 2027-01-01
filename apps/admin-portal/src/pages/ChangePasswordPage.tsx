import { AuthLayout, ChangePasswordForm, useSession, useStartSession } from "@whatsapp/features";
import { Link, useNavigate } from "react-router";

export function ChangePasswordPage() {
  const { data: session } = useSession();
  const startSession = useStartSession();
  const navigate = useNavigate();
  const isTemporary = session?.must_change_password ?? false;
  const done = () => {
    if (session) startSession({ ...session, must_change_password: false });
    void navigate("/", { replace: true });
  };
  return (
    <AuthLayout
      title={isTemporary ? "Set a new password" : "Change password"}
      text={isTemporary ? "You logged in with a temporary password. Choose your own before you go on." : "You stay logged in here."}
    >
      <ChangePasswordForm currentLabel={isTemporary ? "Temporary password" : "Current password"} onDone={done} />
      <p className="text-quiet">Your other logins end when you save.</p>
      {!isTemporary && (
        <Link to="/" className="font-medium text-brand">
          ← Back
        </Link>
      )}
    </AuthLayout>
  );
}
