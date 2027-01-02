import { Button, Input } from "@whatsapp/ui";
import type { FormEvent } from "react";

type Props = { value: string; placeholder: string; onSearch: (text: string) => void };

/** Searches when asked, not with every letter. */
export function SearchField({ value, placeholder, onSearch }: Props) {
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSearch(String(new FormData(event.currentTarget).get("search")).trim());
  };
  return (
    <form role="search" onSubmit={submit} className="flex min-w-60 flex-1 items-end gap-3">
      <Input key={value} label="Search" name="search" type="search" defaultValue={value} placeholder={placeholder} maxLength={100} boxClassName="flex-1" />
      <Button type="submit">Search</Button>
    </form>
  );
}
