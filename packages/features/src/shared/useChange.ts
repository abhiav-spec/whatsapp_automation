import { useMutation, useQueryClient } from "@tanstack/react-query";

/** Sends a change. Afterwards, everything on the screen is loaded again, so that no number is old. */
export function useChange<Input = void, Output = void>(
  send: (input: Input) => Promise<Output>,
  onDone?: (output: Output, input: Input) => void,
) {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: (output, input) => {
      onDone?.(output, input);
      void queries.invalidateQueries({ predicate: ({ queryKey }) => queryKey[0] !== "session" });
    },
  });
}
