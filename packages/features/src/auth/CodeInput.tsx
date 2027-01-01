import { Input } from "@whatsapp/ui";
import type { ComponentProps } from "react";

/** The phone shows a number keyboard. */
export function CodeInput(props: ComponentProps<typeof Input>) {
  return (
    <Input
      inputMode="numeric"
      autoComplete="one-time-code"
      placeholder="000000"
      maxLength={7} // some people type a space in the middle
      {...props}
      className="min-h-14 text-2xl font-medium tracking-[0.3em]"
    />
  );
}
