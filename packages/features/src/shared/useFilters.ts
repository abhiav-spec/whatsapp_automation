import { useEffect, useRef } from "react";
import { useSearchParams } from "react-router";

/** Filters and the page live in the address, so "back" and a copied link show the same list. */
export function useFilters<Name extends string>(...names: Name[]) {
  const [params, setParams] = useSearchParams();
  // The router shows a change a moment later. A second change in that moment must not undo the first.
  const latest = useRef(params);
  useEffect(() => {
    latest.current = params;
  }, [params]);
  const filters = Object.fromEntries(names.map((name) => [name, params.get(name) ?? ""])) as Record<Name, string>;
  const page = Math.max(1, Math.trunc(Number(params.get("page"))) || 1);
  const change = (changes: Partial<Record<Name | "page", string | number>>) => {
    const next = new URLSearchParams(latest.current);
    next.delete("page"); // another filter starts at the first page
    for (const [name, value] of Object.entries(changes)) {
      if (value === "" || (name === "page" && value === 1)) next.delete(name);
      else next.set(name, String(value));
    }
    latest.current = next;
    setParams(next, { preventScrollReset: true });
  };
  return { filters, page, change };
}
