// Who is logged in. Every page asks here.
import { ApiError, api, keepSession, type Session } from "@whatsapp/api-client";
import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

const sessionQuery = queryOptions({
  queryKey: ["session"],
  queryFn: async (): Promise<Session | null> => {
    try {
      return keepSession(await api.get<Session>("/auth/me"));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null; // not logged in
      throw error;
    }
  },
  staleTime: Infinity, // the backend checks every request anyway
});

export const useSession = () => useQuery(sessionQuery);

/** Hides what staff cannot do. The backend refuses it in any case. */
export const useIsAdmin = () => useSession().data?.user.role === "admin";

/** Keep a finished login. Nothing of an earlier user may stay in memory. */
export function useStartSession() {
  const queries = useQueryClient();
  return (session: Session | null) => {
    queries.removeQueries({ predicate: (query) => query.queryKey[0] !== "session" });
    queries.setQueryData(sessionQuery.queryKey, session && keepSession(session));
  };
}

export function useLogout() {
  const startSession = useStartSession();
  return useMutation({ mutationFn: () => api.post("/auth/logout"), onSuccess: () => startSession(null) });
}
