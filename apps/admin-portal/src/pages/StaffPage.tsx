import { api, errorText, type Schemas } from "@whatsapp/api-client";
import { Loaded, useChange, useSession, useUsers, type User } from "@whatsapp/features";
import { Button, Dialog, Input, PageHeader, StatusBadge, Table, buttonLook, showTime, type Column, type Tone } from "@whatsapp/ui";
import { useState } from "react";
import { Link } from "react-router";

type Open = { kind: "create" } | { kind: "password" | "otp" | "switch"; user: User } | null;

function status(user: User): readonly [text: string, tone: Tone] {
  if (!user.is_active) return ["Disabled", "calm"];
  if (user.locked_until && new Date(user.locked_until) > new Date()) return [`Locked until ${showTime(user.locked_until)}`, "warn"];
  return user.last_login_at ? ["Active", "good"] : ["New, not logged in yet", "wait"];
}

export function StaffPage() {
  const { data: session } = useSession();
  const [open, setOpen] = useState<Open>(null);
  const columns: Column<User>[] = [
    { title: "Name", cell: ({ name }) => name },
    { title: "Email", cell: ({ email }) => email },
    { title: "Role", cell: ({ role }) => (role === "admin" ? "Admin" : "Staff") },
    { title: "Status", cell: (user) => <StatusBadge tone={status(user)[1]}>{status(user)[0]}</StatusBadge> },
    { title: "Last login", cell: ({ last_login_at }) => showTime(last_login_at) },
    {
      title: "Actions",
      cell: (user) => (
        <span className="flex flex-wrap gap-2">
          <Link to={`/staff/${user.id}`} className={`${buttonLook()} min-h-9! px-3! text-sm`}>
            Activity
          </Link>
          {user.id === session?.user.id ? (
            <span className="self-center text-quiet">This is you</span>
          ) : (
            <>
              <Button small onClick={() => setOpen({ kind: "password", user })}>
                New password
              </Button>
              {user.role === "admin" && (
                <Button small onClick={() => setOpen({ kind: "otp", user })}>
                  Reset OTP
                </Button>
              )}
              <Button small look={user.is_active ? "danger" : "plain"} onClick={() => setOpen({ kind: "switch", user })}>
                {user.is_active ? "Disable" : "Enable"}
              </Button>
            </>
          )}
        </span>
      ),
    },
  ];
  const close = () => setOpen(null);
  return (
    <>
      <PageHeader title="Staff" text="Only an admin can create accounts. Staff cannot sign up alone.">
        <Button look="main" onClick={() => setOpen({ kind: "create" })}>
          Create account
        </Button>
      </PageHeader>
      <Loaded from={useUsers()}>{(users) => <Table label="Staff" columns={columns} rows={users} rowKey={({ id }) => id} />}</Loaded>
      <p className="text-quiet">“New password” gives a temporary password that you see once. At the next login, the person must choose a new one.</p>
      {open?.kind === "create" && <CreateDialog onClose={close} />}
      {open?.kind === "password" && <PasswordDialog user={open.user} onClose={close} />}
      {open?.kind === "otp" && <OtpDialog user={open.user} onClose={close} />}
      {open?.kind === "switch" && <SwitchDialog user={open.user} onClose={close} />}
    </>
  );
}

type Props = { user: User; onClose: () => void };

function CreateDialog({ onClose }: { onClose: () => void }) {
  const create = useChange((input: Schemas["CreateUserInput"]) => api.post<Schemas["CreateUserDto"]>("/users", input));
  if (create.data) return <TemporaryPassword name={create.data.user.name} password={create.data.temporary_password} onClose={onClose} />;
  const run = (form: FormData) => create.mutate({ name: String(form.get("name")), email: String(form.get("email")) });
  return (
    <Dialog title="Create a staff account" action={{ text: "Create account", run }} busy={create.isPending} error={create.error && errorText(create.error)} onClose={onClose}>
      <Input label="Name" name="name" required maxLength={100} autoComplete="off" />
      <Input label="Email" name="email" type="email" required maxLength={254} autoComplete="off" hint="The person logs in with it." />
    </Dialog>
  );
}

function PasswordDialog({ user, onClose }: Props) {
  const reset = useChange(() => api.post<Schemas["ResetPasswordDto"]>(`/users/${user.id}/reset-password`));
  if (reset.data) return <TemporaryPassword name={user.name} password={reset.data.temporary_password} onClose={onClose} />;
  return (
    <Dialog title={`New password for ${user.name}?`} action={{ text: "Give a new password", run: () => reset.mutate() }} busy={reset.isPending} error={reset.error && errorText(reset.error)} onClose={onClose}>
      <p>The old password stops working and {user.name} is logged out everywhere.</p>
    </Dialog>
  );
}

function TemporaryPassword({ name, password, onClose }: { name: string; password: string; onClose: () => void }) {
  const [copied, setCopied] = useState("");
  const copy = () =>
    navigator.clipboard.writeText(password).then(
      () => setCopied("Copied."),
      () => setCopied("Your browser does not allow copying. Write it down."),
    );
  return (
    <Dialog title={`Temporary password for ${name}`} closeText="Done" onClose={onClose}>
      <p>Give it to {name} yourself. You see it only now.</p>
      <p className="rounded-lg bg-head px-4 py-3.5 text-lg font-semibold break-all select-all">{password}</p>
      <div className="flex items-center gap-3">
        <Button onClick={() => void copy()}>Copy</Button>
        <span role="status">{copied}</span>
      </div>
    </Dialog>
  );
}

function OtpDialog({ user, onClose }: Props) {
  const reset = useChange(() => api.post(`/users/${user.id}/reset-otp`), onClose);
  return (
    <Dialog title={`Reset the OTP of ${user.name}?`} action={{ text: "Reset OTP", look: "danger", run: () => reset.mutate() }} busy={reset.isPending} error={reset.error && errorText(reset.error)} onClose={onClose}>
      <p>Do this only if the phone is lost, and after you spoke to {user.name}. At the next login, a new phone is connected.</p>
    </Dialog>
  );
}

function SwitchDialog({ user, onClose }: Props) {
  const { is_active: isActive, name } = user;
  const change = useChange(() => api.patch(`/users/${user.id}`, { is_active: !isActive }), onClose);
  const word = isActive ? "Disable" : "Enable";
  return (
    <Dialog title={`${word} the account of ${name}?`} action={{ text: word, look: isActive ? "danger" : "main", run: () => change.mutate() }} busy={change.isPending} error={change.error && errorText(change.error)} onClose={onClose}>
      <p>{isActive ? `${name} is logged out at once and cannot log in again. Campaigns and customers stay.` : `${name} can log in again with the old password.`}</p>
    </Dialog>
  );
}
