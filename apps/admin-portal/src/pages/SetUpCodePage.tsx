import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { AuthLayout, CodeInput, useStartSession } from "@whatsapp/features";
import { Button, ErrorMessage, Loading } from "@whatsapp/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation } from "react-router";
import { RecoveryCodes } from "./RecoveryCodes";

export function SetUpCodePage() {
  const startSession = useStartSession();
  const { state } = useLocation();
  const [code, setCode] = useState("");
  // A query and not a mutation, so that it runs once. Every call makes a new secret.
  const setup = useQuery({
    queryKey: ["otp-setup"],
    queryFn: () => api.post<Schemas["SetupOtpDto"]>("/auth/otp/setup"),
    staleTime: Infinity,
    gcTime: 0, // the secret does not stay in memory
    retry: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
  const confirm = useMutation({
    mutationFn: () => api.post<Schemas["ConfirmOtpDto"]>("/auth/otp/confirm", { code }),
    onError: () => setCode(""),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    confirm.mutate();
  };

  // The login starts only after the codes were seen, because then this page closes.
  if (confirm.data) {
    const { session, recovery_codes } = confirm.data;
    return <RecoveryCodes codes={recovery_codes} onDone={() => startSession(session)} />;
  }
  return (
    <AuthLayout title="Set up your login code" text="You do this only once. After this, every login needs a code from your phone.">
      {setup.isPending && <Loading />}
      {setup.error && <ErrorMessage>{errorText(setup.error)}</ErrorMessage>}
      {setup.data && (
        <form onSubmit={submit} className="flex flex-col gap-5 text-base">
          <Step number={1}>Install Google Authenticator or Microsoft Authenticator on your phone.</Step>
          <Step number={2}>
            Scan this QR code with the app.
            <div className="flex flex-wrap items-center gap-4">
              <QRCodeSVG value={setup.data.uri} size={164} marginSize={2} title="QR code for the authenticator app" />
              <div className="flex min-w-0 flex-1 basis-44 flex-col gap-1 text-[15px]">
                <span className="text-quiet">Cannot scan? Type this key:</span>
                <span className="font-semibold tracking-wide break-words">{setup.data.secret.match(/.{1,4}/g)?.join(" ")}</span>
              </div>
            </div>
          </Step>
          <Step number={3}>
            <CodeInput label="Enter the 6-digit code from the app" value={code} required minLength={6} onChange={(e) => setCode(e.target.value)} />
          </Step>
          {confirm.error && <ErrorMessage>{errorText(confirm.error)}</ErrorMessage>}
          <Button type="submit" look="main" busy={confirm.isPending} className="min-h-12 text-base">
            Confirm the code
          </Button>
        </form>
      )}
      <Link to="/login" state={state} className="font-medium text-brand">
        ← Back to login
      </Link>
    </AuthLayout>
  );
}

function Step({ number, children }: { number: number; children: ReactNode }) {
  return (
    <div className="flex gap-3">
      <span className="size-7 flex-none rounded-full bg-good text-center leading-7 font-semibold text-good-ink">{number}</span>
      <div className="flex min-w-0 flex-1 flex-col gap-3">{children}</div>
    </div>
  );
}
