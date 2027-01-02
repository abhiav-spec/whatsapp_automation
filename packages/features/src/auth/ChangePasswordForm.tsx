import { api, errorText } from "@whatsapp/api-client";
import { Button, ErrorMessage, Input } from "@whatsapp/ui";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";

const Passwords = z
  .object({
    current: z.string().min(1, "Enter this password."),
    next: z.string().min(12, "Use at least 12 characters.").max(128, "Use at most 128 characters."),
    again: z.string(),
  })
  .refine((input) => input.next === input.again, { path: ["again"], message: "This is not the same password." });

type Props = { currentLabel: string; onDone: () => void };

export function ChangePasswordForm({ currentLabel, onDone }: Props) {
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(Passwords),
    defaultValues: { current: "", next: "", again: "" },
  });
  const change = useMutation({
    mutationFn: ({ current, next }: z.infer<typeof Passwords>) =>
      api.post("/auth/change-password", { current_password: current, new_password: next }),
    onSuccess: onDone,
  });
  const { errors } = formState;
  return (
    <form noValidate onSubmit={handleSubmit((input) => change.mutate(input))} className="flex flex-col gap-5">
      {change.error && <ErrorMessage>{errorText(change.error)}</ErrorMessage>}
      <Input className="min-h-12 text-base" label={currentLabel} type="password" autoComplete="current-password" autoFocus error={errors.current?.message} {...register("current")} />
      <Input className="min-h-12 text-base" label="New password" type="password" autoComplete="new-password" hint="At least 12 characters. A short sentence is easy to remember." error={errors.next?.message} {...register("next")} />
      <Input className="min-h-12 text-base" label="New password again" type="password" autoComplete="new-password" error={errors.again?.message} {...register("again")} />
      <Button type="submit" look="main" busy={change.isPending} className="min-h-12 text-base">
        Save password
      </Button>
    </form>
  );
}
