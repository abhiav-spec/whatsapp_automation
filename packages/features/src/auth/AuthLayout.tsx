import { Logo } from "@whatsapp/ui";
import type { ReactNode } from "react";

type Props = { title: string; text: string; children: ReactNode };

/** All pages before the login. The picture is hidden on a small screen. */
export function AuthLayout({ title, text, children }: Props) {
  return (
    <div className="flex min-h-screen bg-white">
      <main className="flex min-w-0 flex-1 flex-col gap-10 px-6 py-10 sm:px-18">
        <Logo />
        <div className="flex flex-1 items-center justify-center">
          <div className="flex w-full max-w-[420px] flex-col gap-6">
            <div className="flex flex-col gap-2">
              <h1 className="text-[32px] leading-tight font-semibold tracking-tight">{title}</h1>
              <p className="text-base text-quiet">{text}</p>
            </div>
            {children}
          </div>
        </div>
      </main>
      <aside className="hidden flex-1 flex-col items-center justify-center gap-12 bg-deep p-18 text-white lg:flex">
        <div aria-hidden className="flex w-full max-w-[440px] flex-col gap-3 text-[17px]">
          <div className="flex w-5/6 flex-col gap-2.5 self-end rounded-2xl rounded-br-sm bg-white px-5 pt-4.5 pb-3.5 text-ink">
            <span>Hi Asha, our Diwali offer is here. Get 20% off this week.</span>
            <span className="text-sm text-quiet">Reply STOP to get no more offers.</span>
            <span className="flex items-center gap-1.5 self-end text-[13px] text-quiet">
              10:20
              <svg viewBox="0 0 20 12" fill="none" stroke="#1677c8" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" className="w-5">
                <path d="M1 6.5l3.5 3.5L12 2M8.5 9l1 1L17.5 2" />
              </svg>
            </span>
          </div>
          <div className="self-start rounded-2xl rounded-bl-sm bg-deep-2 px-5 py-3.5">PRICE</div>
          <div className="self-end rounded-2xl rounded-br-sm bg-white px-5 py-3.5 text-ink">Here is our price list.</div>
        </div>
        <p className="w-full max-w-[440px] text-2xl leading-snug font-medium tracking-tight text-balance">
          WhatsApp offers, only for customers who agreed to get them.
        </p>
      </aside>
    </div>
  );
}
