/** The days of an activation on a line that every row shares, with today marked. */

import { formatDay } from "../lib/format";
import { placeOnStrip } from "./dateScale";

interface Props {
  start: string;
  end: string;
  tone: string;
}

export function DateStrip({ start, end, tone }: Props) {
  const { left, width, today } = placeOnStrip(start, end, new Date());
  return (
    <span className="date-strip">
      <span className="date-track" aria-hidden="true">
        <i className="date-span" data-tone={tone} style={{ left: `${left}%`, width: `${width}%` }} />
        <i className="date-today" style={{ left: `${today}%` }} />
      </span>
      <small>
        {formatDay(start)} to {formatDay(end)}
      </small>
    </span>
  );
}
