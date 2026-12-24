/** Stock drawn as a short row of crates, always beside the exact number. */

const UNITS_PER_CRATE = 10;
const MOST_CRATES = 6;

interface Props {
  units: number;
  isLow: boolean;
}

export function CrateMeter({ units, isLow }: Props) {
  const crates = Math.min(Math.ceil(Math.max(units, 0) / UNITS_PER_CRATE), MOST_CRATES);
  return (
    <span className="crates" data-low={isLow} aria-hidden="true">
      {Array.from({ length: crates }, (_, index) => (
        <i key={index} />
      ))}
    </span>
  );
}
