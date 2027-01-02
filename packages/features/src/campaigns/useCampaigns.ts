import { api, query, type Page, type Schemas } from "@whatsapp/api-client";
import { keepPreviousData, useQuery } from "@tanstack/react-query";

export type Campaign = Schemas["CampaignDetailsDto"];
export type CampaignRow = Schemas["CampaignInListDto"];
export type Template = Schemas["TemplateDto"];
export type Variables = Record<string, Schemas["Variable"]>;

const RUNS = new Set<Schemas["CampaignStatus"]>(["sending", "scheduled"]);
const WHILE_RUNNING = 10_000;

export const useCampaigns = (filters: { search?: string; status?: string; created_by?: string }, page: number) =>
  useQuery({
    queryKey: ["campaigns", filters, page],
    queryFn: () => api.get<Page<CampaignRow>>(`/campaigns${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
  });

export const useCampaign = (id: string) =>
  useQuery({
    queryKey: ["campaign", id],
    queryFn: () => api.get<Campaign>(`/campaigns/${id}`),
    refetchInterval: ({ state }) => state.data && RUNS.has(state.data.status) && WHILE_RUNNING,
  });

export const useCampaignReport = (id: string) =>
  useQuery({
    queryKey: ["report", id],
    queryFn: () => api.get<Schemas["CampaignReportDto"]>(`/campaigns/${id}/report`),
    refetchInterval: ({ state }) => state.data && RUNS.has(state.data.status) && WHILE_RUNNING,
  });

export const useCampaignPreview = (id: string, isWanted: boolean) =>
  useQuery({
    queryKey: ["preview", id],
    queryFn: () => api.get<Schemas["PreviewDto"]>(`/campaigns/${id}/preview`),
    enabled: isWanted,
    staleTime: 0,
  });

/** The templates that a campaign can use. */
export const useUsableTemplates = () =>
  useQuery({
    queryKey: ["templates", "usable"],
    queryFn: async () => (await api.all<Template>("/templates")).filter(({ can_use }) => can_use),
  });

export const LANGUAGES: Record<string, string> = { en: "English", hi: "Hindi" };
export const languageName = (code: string) => LANGUAGES[code.slice(0, 2)] ?? code;
