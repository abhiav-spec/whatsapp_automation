import { errorText } from "@whatsapp/api-client";
import { Button, ErrorMessage, Loading } from "@whatsapp/ui";
import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

type Props<T> = { from: UseQueryResult<T>; children: (data: T) => ReactNode };

/** Shows data when it is there. Older data stays visible when a new try fails. */
export function Loaded<T>({ from: { data, error, refetch, isFetching }, children }: Props<T>) {
  return (
    <>
      {error && (
        <div className="flex flex-col items-start gap-3">
          <ErrorMessage>{errorText(error)}</ErrorMessage>
          <Button busy={isFetching} onClick={() => void refetch()}>
            Try again
          </Button>
        </div>
      )}
      {data !== undefined ? children(data) : !error && <Loading />}
    </>
  );
}
