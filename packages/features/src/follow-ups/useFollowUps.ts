import { api, query, type Page, type Schemas } from "@whatsapp/api-client";
import { keepPreviousData, useQuery } from "@tanstack/react-query";

export type FollowUp = Schemas["FollowUpDto"];

export const useFollowUps = (filters: { status?: string; assigned_to?: string }, page: number) =>
  useQuery({
    queryKey: ["follow-ups", filters, page],
    queryFn: () => api.get<Page<FollowUp>>(`/follow-ups${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
    refetchInterval: 60_000,
  });

export const REASONS: Record<string, string> = {
  asked_for_person: "Asked for a person",
  may_be_stop: "Maybe wants to stop offers",
  no_match: "We did not understand the message",
  too_many_messages: "Wrote many messages",
  too_late: "Our answer came too late",
  reply_failed: "Our answer could not be sent",
};
export const customerName = ({ customer_name, customer_phone }: FollowUp) => customer_name ?? customer_phone ?? "Customer";
