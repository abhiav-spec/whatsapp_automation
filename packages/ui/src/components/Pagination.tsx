import { showNumber } from "../format";
import { Button } from "./Button";

type Props = { page: number; page_size: number; total: number; onPage: (page: number) => void };

export function Pagination({ page, page_size, total, onPage }: Props) {
  const last = Math.min(page * page_size, total);
  const first = Math.min((page - 1) * page_size + 1, last);
  return (
    <nav aria-label="Pages" className="flex flex-wrap items-center justify-between gap-3">
      <span role="status" className="text-quiet">
        {showNumber(first)} to {showNumber(last)} of {showNumber(total)}
      </span>
      {(page > 1 || last < total) && (
        <span className="flex gap-3">
          <Button disabled={page <= 1} onClick={() => onPage(page - 1)}>
            Previous
          </Button>
          <Button disabled={last >= total} onClick={() => onPage(page + 1)}>
            Next
          </Button>
        </span>
      )}
    </nav>
  );
}
