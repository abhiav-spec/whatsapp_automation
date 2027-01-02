import { AuthLayout, LoginForm, useStartSession } from "@whatsapp/features";

export function LoginPage() {
  const startSession = useStartSession();
  return (
    <AuthLayout title="Staff login" text="Use the email and password that you got from your admin.">
      <LoginForm buttonText="Log in" onDone={({ session }) => session && startSession(session)} />
      <p className="border-t border-line pt-6 text-quiet">Forgot your password? Ask an admin to reset it.</p>
    </AuthLayout>
  );
}
