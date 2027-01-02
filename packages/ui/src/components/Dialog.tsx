import { useEffect, useRef, type FormEvent, type ReactNode } from "react";
import { Button } from "./Button";
import { ErrorMessage } from "./ErrorMessage";

type Props = {
  title: string;
  /** Without an action, the dialog only shows something. */
  action?: { text: string; look?: "main" | "danger"; disabled?: boolean; run: (form: FormData) => void };
  busy?: boolean;
  error?: string | null;
  closeText?: string;
  onClose: () => void;
  children: ReactNode;
};

/** The browser keeps the keyboard inside, and closes it with Esc. Show it only while it is needed. */
export function Dialog({ title, action, busy = false, error, closeText = "Cancel", onClose, children }: Props) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = box.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    action?.run(new FormData(event.currentTarget));
  };
  return (
    <dialog
      ref={box}
      aria-label={title}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
      className="m-auto w-[min(32rem,calc(100vw-2rem))] rounded-xl border border-line bg-white text-ink backdrop:bg-ink/50"
    >
      <form onSubmit={submit} className="flex flex-col gap-5 p-5 sm:p-6">
        <h2 className="text-xl font-semibold">{title}</h2>
        {children}
        {error && <ErrorMessage>{error}</ErrorMessage>}
        <div className="flex flex-wrap justify-end gap-3">
          <Button onClick={onClose} disabled={busy}>
            {closeText}
          </Button>
          {action && (
            <Button type="submit" look={action.look ?? "main"} busy={busy} disabled={action.disabled}>
              {action.text}
            </Button>
          )}
        </div>
      </form>
    </dialog>
  );
}
