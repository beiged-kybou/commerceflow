/** A button that opens a sheet, for forms that belong to one record. */

import { type ReactNode, useState } from "react";

import { Sheet } from "./Sheet";

interface Props {
  label: string;
  className?: string;
  children: (close: () => void) => ReactNode;
}

export function SheetButton({ label, className = "secondary", children }: Props) {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return (
    <>
      <button type="button" className={className} onClick={() => setOpen(true)}>
        {label}
      </button>
      <Sheet title={label} open={open} onClose={close}>
        {children(close)}
      </Sheet>
    </>
  );
}
