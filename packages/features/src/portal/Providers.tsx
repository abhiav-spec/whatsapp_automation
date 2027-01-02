// Login and data loading.
import { ApiError, setUpApi, type Portal } from "@whatsapp/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { RouterProvider, type createBrowserRouter } from "react-router";

function createQueries(portal: Portal): QueryClient {
  const queries = new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        // Another try helps only when the server was away, not when it said no.
        retry: (count, error) => count < 2 && error instanceof ApiError && (error.status === 0 || error.status >= 500),
      },
    },
  });
  setUpApi({ portal, onLoggedOut: () => queries.setQueryData(["session"], null) });
  return queries;
}

type Props = { portal: Portal; router: ReturnType<typeof createBrowserRouter> };

export function Providers({ portal, router }: Props) {
  const [queries] = useState(() => createQueries(portal));
  return (
    <QueryClientProvider client={queries}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
