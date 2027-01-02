import { api, type Schemas } from "@whatsapp/api-client";
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { useChange } from "../shared/useChange";
import { useQueryClient } from "@tanstack/react-query";

export type Import = Schemas["ImportDto"];

export const useUploadContacts = (onDone: (upload: Import) => void) =>
  useChange((file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<Import>("/contacts/import", form);
  }, onDone);

/** Asks again every second, until all rows are read. */
export function useImport(id: string) {
  const queries = useQueryClient();
  const upload = useQuery({
    queryKey: ["import", id],
    queryFn: () => api.get<Import>(`/imports/${id}`),
    refetchInterval: ({ state }) => (state.data?.status === "processing" ? 1000 : false),
  });
  const isDone = upload.data?.status === "completed";
  useEffect(() => {
    // There are new customers and tags now.
    if (isDone) void queries.invalidateQueries({ predicate: ({ queryKey }) => ["contacts", "tags", "dashboard"].includes(String(queryKey[0])) });
  }, [isDone, queries]);
  return upload;
}
