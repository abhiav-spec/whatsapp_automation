import { api, type Schemas } from "@whatsapp/api-client";
import { useIsAdmin } from "../auth/useCurrentUser";
import { useQuery } from "@tanstack/react-query";

export type User = Schemas["modules__users__dto__user_dto__UserDto"];

/** Every account, also the disabled ones, because their campaigns stay. Staff may not see them, so nothing is asked. */
export const useUsers = () => useQuery({ queryKey: ["users"], queryFn: () => api.all<User>("/users"), enabled: useIsAdmin() });
