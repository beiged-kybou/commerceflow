/** Wraps a row of choices and slides one marker to whichever is current. */

import { type ReactNode, useLayoutEffect, useRef } from "react";

const CURRENT = '[aria-current="page"], [aria-pressed="true"]';

interface Props {
  className: string;
  /** Changes whenever the current choice does. */
  current: string;
  children: ReactNode;
}

export function SlidingMarker({ className, current, children }: Props) {
  const rowRef = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const row = rowRef.current!;
    /** Copies the position of the current choice into CSS variables. */
    const place = () => {
      const choice = row.querySelector<HTMLElement>(CURRENT);
      row.style.setProperty("--marker-x", `${choice?.offsetLeft ?? 0}px`);
      row.style.setProperty("--marker-width", `${choice?.offsetWidth ?? 0}px`);
    };
    place();
    const observer = new ResizeObserver(place);
    observer.observe(row);
    for (const choice of row.children) observer.observe(choice);
    return () => observer.disconnect();
  }, [current]);

  return (
    <div ref={rowRef} className={`sliding ${className}`}>
      {children}
    </div>
  );
}
