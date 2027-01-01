import { api, type Schemas } from "@whatsapp/api-client";
import { keepPreviousData, useQuery } from "@tanstack/react-query";

/** Also gives the numbers in the menu, so both always agree. */
export const useDashboard = (days = 30) =>
  useQuery({
    queryKey: ["dashboard", days],
    queryFn: () => api.get<Schemas["DashboardDto"]>(`/dashboard?days=${days}`),
    refetchInterval: 60_000,
    placeholderData: keepPreviousData,
  });
