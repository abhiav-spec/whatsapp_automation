import { api, errorText, type Session } from "@whatsapp/api-client";
import { AuthLayout, CodeInput, useStartSession } from "@whatsapp/features";
import { Button, ErrorMessage, Input } from "@whatsapp/ui";
import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useLocation } from "react-router";

export function EnterCodePage() {
  const startSession = useStartSession();
  const { state } = useLocation();
  const [code, setCode] = useState("");
  const [hasNoPhone, setHasNoPhone] = useState(false);
  const verify = useMutation({
    mutationFn: () => api.post<Session>("/auth/otp/verify", { code: code.trim() }),
    onSuccess: startSession,
    onError: () => setCode(""),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    verify.mutate();
  };
  const switchKind = () => {
    setHasNoPhone(!hasNoPhone);
    setCode("");
    verify.reset();
  };
  const field = { value: code, required: true, minLength: 6, autoFocus: true, onChange: (e: { target: HTMLInputElement }) => setCode(e.target.value) };
  return (
    <AuthLayout
      title={hasNoPhone ? "Enter a recovery code" : "Enter your login code"}
      text={
        hasNoPhone
          ? "You saved 10 of these codes when you set up your login. Each one works once."
          : "Open the authenticator app on your phone. The code changes every 30 seconds."
      }
    >
      <form onSubmit={submit} className="flex flex-col gap-6">
        {verify.error && <ErrorMessage>{errorText(verify.error)}</ErrorMessage>}
        {hasNoPhone ? (
          <Input key="recovery" className="min-h-12 text-base" label="Recovery code" autoComplete="off" placeholder="ABCD-EFGH-IJKL-MNOP" maxLength={30} {...field} />
        ) : (
          <CodeInput key="code" label="6-digit code" {...field} />
        )}
        <Button type="submit" look="main" busy={verify.isPending} className="min-h-12 text-base">
          Log in
        </Button>
      </form>
      <div className="flex flex-col items-start gap-2 border-t border-line pt-5 text-quiet">
        <button type="button" onClick={switchKind} className="min-h-8 font-medium text-brand underline">
          {hasNoPhone ? "Use the code from my phone" : "I do not have my phone"}
        </button>
        <span>Phone and recovery codes lost? Ask another admin to reset your OTP.</span>
        <Link to="/login" state={state} className="min-h-8 font-medium text-brand">
          ← Back to login
        </Link>
      </div>
    </AuthLayout>
  );
}
