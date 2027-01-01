// Login and data loading.
import { ApiError, setUpApi } from "@whatsapp/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { RouterProvider, type createBrowserRouter } from "react-router";

function createQueries(): QueryClient {
  const queries = new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        // Another try helps only when the server was away, not when it said no.
        retry: (count, error) => count < 2 && error instanceof ApiError && (error.status === 0 || error.status >= 500),
      },
    },
  });
  setUpApi({ portal: "admin", onLoggedOut: () => queries.setQueryData(["session"], null) });
  return queries;
}

export function Providers({ router }: { router: ReturnType<typeof createBrowserRouter> }) {
  const [queries] = useState(createQueries);
  return (
    <QueryClientProvider client={queries}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
