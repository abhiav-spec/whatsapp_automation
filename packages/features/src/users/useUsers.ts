import { api, type Schemas } from "@whatsapp/api-client";
import { useQuery } from "@tanstack/react-query";

export type User = Schemas["modules__users__dto__user_dto__UserDto"];

/** Every account, also the disabled ones, because their campaigns stay. Only for admins. */
export const useUsers = () => useQuery({ queryKey: ["users"], queryFn: () => api.all<User>("/users") });
