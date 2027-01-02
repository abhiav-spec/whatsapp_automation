import { api, query, type Page, type Schemas } from "@whatsapp/api-client";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useChange } from "../shared/useChange";

export type Contact = Schemas["ContactDto"];
export type ContactDetails = Schemas["ContactDetailsDto"];
export type ContactFilters = { search?: string; tag_id?: string; consent_status?: string };

export const useContacts = (filters: ContactFilters, page: number) =>
  useQuery({
    queryKey: ["contacts", filters, page],
    queryFn: () => api.get<Page<Contact>>(`/contacts${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
  });

export const useContact = (id: string) =>
  useQuery({ queryKey: ["contact", id], queryFn: () => api.get<ContactDetails>(`/contacts/${id}`) });

export const useTags = () => useQuery({ queryKey: ["tags"], queryFn: () => api.get<Schemas["TagDto"][]>("/tags") });

export const useCreateContact = (onDone: (contact: Contact) => void) =>
  useChange((input: Schemas["CreateContactInput"]) => api.post<Contact>("/contacts", input), onDone);

export const useUpdateContact = (id: string) =>
  useChange((input: Schemas["UpdateContactInput"]) => api.patch<Contact>(`/contacts/${id}`, input));
