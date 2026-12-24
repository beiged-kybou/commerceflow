/** Moves through a long list one page at a time. */

import { formatNumber } from "../lib/format";

export const PAGE_SIZE = 15;

interface Props {
  offset: number;
  total: number;
  onMove: (offset: number) => void;
}

export function Pager({ offset, total, onMove }: Props) {
  if (total <= PAGE_SIZE) return null;
  const last = Math.min(offset + PAGE_SIZE, total);
  return (
    <nav className="pager" aria-label="Pages">
      <button type="button" className="quiet" disabled={offset === 0} onClick={() => onMove(offset - PAGE_SIZE)}>
        Newer
      </button>
      <span>
        {formatNumber(offset + 1)} to {formatNumber(last)} of {formatNumber(total)}
      </span>
      <button type="button" className="quiet" disabled={last === total} onClick={() => onMove(offset + PAGE_SIZE)}>
        Older
      </button>
    </nav>
  );
}
