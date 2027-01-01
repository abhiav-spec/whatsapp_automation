import type { Schemas } from "@whatsapp/api-client";
import { AuthLayout, LoginForm, useStartSession } from "@whatsapp/features";
import { useLocation, useNavigate } from "react-router";

export function LoginPage() {
  const navigate = useNavigate();
  const startSession = useStartSession();
  const { state } = useLocation(); // the page somebody wanted to see
  const next = (answer: Schemas["LoginDto"]) => {
    if (answer.next === "enter_otp") void navigate("/login/code", { state });
    else if (answer.next === "set_up_otp") void navigate("/login/set-up", { state });
    else if (answer.session) startSession(answer.session);
  };
  return (
    <AuthLayout title="Admin login" text="Use the email and password of your admin account.">
      <LoginForm buttonText="Continue" onDone={next} />
      <p className="text-quiet">Next: the 6-digit code from your authenticator app.</p>
      <p className="border-t border-line pt-6 text-quiet">Forgot your password? Ask another admin to reset it.</p>
    </AuthLayout>
  );
}
