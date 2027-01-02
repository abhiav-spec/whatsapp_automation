import type { Variables } from "./useCampaigns";

type Props = { header?: string; body: string; footer?: string; buttons?: string[]; variables?: Variables };

/** The message as a customer sees it. Gaps that are not filled stay visible. */
export function MessagePreview({ header, body, footer, buttons = [], variables = {} }: Props) {
  const filled = body.replace(/\{\{(\w+)\}\}/g, (gap, name: string) => {
    const value = Object.hasOwn(variables, name) ? variables[name] : undefined;
    return (value?.use === "customer_name" ? "Asha" : value?.text) || gap;
  });
  return (
    <div className="rounded-[10px] bg-head px-4 py-5">
      <div className="flex flex-col gap-2 rounded-xl rounded-tl-sm border border-line bg-white px-4 py-3 break-words whitespace-pre-wrap">
        {header && <strong className="font-semibold">{header}</strong>}
        <span>{filled || "Choose a template first."}</span>
        {footer && <span className="text-sm text-quiet">{footer}</span>}
      </div>
      {buttons.map((text, place) => (
        <div key={place} className="mt-1.5 rounded-lg border border-line bg-white py-2 text-center font-medium text-brand">
          {text}
        </div>
      ))}
    </div>
  );
}
