import type { ComponentProps } from "react";

const LOOKS = {
  main: "border-brand bg-brand text-white hover:bg-brand-dark",
  plain: "border-edge bg-white text-ink hover:bg-head",
  danger: "border-[#dfb3ad] bg-white text-[#9c2317] hover:bg-bad",
};

/** Also for links that look like a button. */
export const buttonLook = (look: keyof typeof LOOKS = "plain") =>
  `inline-flex min-h-11 items-center justify-center rounded-lg border px-4.5 font-semibold whitespace-nowrap no-underline disabled:opacity-60 ${LOOKS[look]}`;

type Props = ComponentProps<"button"> & { small?: boolean; look?: keyof typeof LOOKS; busy?: boolean };

/** While busy it cannot be pressed twice. */
export function Button({ look, small, busy = false, disabled, className = "", ...rest }: Props) {
  return (
    <button
      type="button"
      {...rest}
      disabled={disabled || busy}
      aria-busy={busy}
      className={`${buttonLook(look)} ${small ? "min-h-9! px-3! text-sm" : ""} ${className}`}
    />
  );
}
