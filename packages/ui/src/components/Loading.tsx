/** For a moment nothing is shown, so that a fast answer does not flicker. */
export function Loading() {
  return (
    <p role="status" className="animate-[appear_0s_0.3s_both] text-quiet">
      Loading…
    </p>
  );
}
