import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Button, ErrorMessage, Input } from "@whatsapp/ui";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";

const Login = z.object({
  email: z.string().trim().min(1, "Enter your email."),
  password: z.string().min(1, "Enter your password."),
});

type Props = { buttonText: string; onDone: (answer: Schemas["LoginDto"]) => void };

export function LoginForm({ buttonText, onDone }: Props) {
  const { register, handleSubmit, formState, resetField, setFocus } = useForm({
    resolver: zodResolver(Login),
    defaultValues: { email: "", password: "" },
  });
  const login = useMutation({
    mutationFn: (input: z.infer<typeof Login>) => api.post<Schemas["LoginDto"]>("/auth/login", input),
    onSuccess: onDone,
    onError: () => {
      resetField("password");
      setFocus("password");
    },
  });
  return (
    <form noValidate onSubmit={handleSubmit((input) => login.mutate(input))} className="flex flex-col gap-6">
      {login.error && <ErrorMessage>{errorText(login.error)}</ErrorMessage>}
      <Input className="min-h-12 text-base" label="Email" type="email" autoComplete="username" autoFocus error={formState.errors.email?.message} {...register("email")} />
      <Input className="min-h-12 text-base" label="Password" type="password" autoComplete="current-password" error={formState.errors.password?.message} {...register("password")} />
      <Button type="submit" look="main" busy={login.isPending} className="min-h-12 text-base">
        {buttonText}
      </Button>
    </form>
  );
}
