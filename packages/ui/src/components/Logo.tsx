/** A placeholder until the real logo is here. */
export function Logo({ onDark = false }: { onDark?: boolean }) {
  return (
    <span className="flex items-center gap-3 text-lg font-semibold">
      <svg viewBox="0 0 36 36" aria-hidden className="size-9 flex-none">
        <rect width="36" height="36" rx="9" className={onDark ? "fill-white" : "fill-brand"} />
        <path
          d="M10 11.5h16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H16l-5 4v-4h-1a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2z"
          className={onDark ? "fill-brand" : "fill-white"}
        />
      </svg>
      Sundarkhad
    </span>
  );
}
