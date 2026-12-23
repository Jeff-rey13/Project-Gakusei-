"use client";

import { AnimatePresence, motion } from "motion/react";
import { useId, useState } from "react";

type Props = { label: string; className?: string; children: React.ReactNode };

export function Disclosure({ label, className, children }: Props) {
  const [open, setOpen] = useState(false);
  const panel = useId();
  return (
    <div className={className}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-1.5 font-medium"
      >
        <motion.svg aria-hidden viewBox="0 0 16 16" animate={{ rotate: open ? 90 : 0 }} className="h-3.5 w-3.5">
          <path d="M6 3.5 10.5 8 6 12.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </motion.svg>
        <span>{label}</span>
      </button>
      <AnimatePresence initial={false}>
        {open && (
          // Animating to height "auto" is what <details> can't do; padding lives on the children
          // so the collapsed height really reaches zero.
          <motion.div
            id={panel}
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            {children}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
