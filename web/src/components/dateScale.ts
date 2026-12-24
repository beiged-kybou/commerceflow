/** Places days on a line that runs from three months ago to one month ahead. */

const DAY_MS = 86_400_000;
const DAYS_BEFORE = 90;
const DAYS_AFTER = 30;
const LENGTH = DAYS_BEFORE + DAYS_AFTER;

const clamp = (share: number): number => Math.min(Math.max(share, 0), 100);

/** Returns the position of a span and of today, in percent of the line. */
export function placeOnStrip(start: string, end: string, now: Date) {
  const position = (time: number) => clamp(((time - now.getTime()) / DAY_MS + DAYS_BEFORE) * (100 / LENGTH));
  const left = position(Date.parse(start));
  // The last day counts in full.
  const right = position(Date.parse(end) + DAY_MS);
  return { left, width: right - left, today: DAYS_BEFORE * (100 / LENGTH) };
}
