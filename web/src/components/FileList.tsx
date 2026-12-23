"use client";

import { AnimatePresence, motion } from "motion/react";
import type { FileInfo } from "@/lib/api";

type Props = {
  files: FileInfo[];
  selected: Set<string>;
  onToggle: (id: string) => void;
  onRemove: (id: string) => void;
};

export function FileList({ files, selected, onToggle, onRemove }: Props) {
  if (!files.length) return <p className="text-sm text-slate-500">No files yet. Upload a PDF, DOCX or TXT file.</p>;
  return (
    <ul className="space-y-2">
      <AnimatePresence initial={false}>
        {files.map((file) => (
          <motion.li
            key={file.id}
            layout
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, x: 24 }}
            className="glass-inset rounded-2xl px-3 py-2.5"
          >
            <div className="flex items-center gap-3">
              <input
                type="checkbox"
                className="h-4 w-4 accent-indigo-600"
                checked={selected.has(file.id)}
                onChange={() => onToggle(file.id)}
                aria-label={`Search ${file.name}`}
              />
              <span className="min-w-0 flex-1 truncate text-sm font-medium">{file.name}</span>
              <span className="text-xs text-slate-500">
                {file.pages} {file.pages === 1 ? "page" : "pages"}
              </span>
              <button
                type="button"
                onClick={() => onRemove(file.id)}
                className="text-xs text-slate-500 underline transition-colors hover:text-red-700"
              >
                Remove
              </button>
            </div>
            {file.warnings.map((warning) => (
              <p key={warning} className="mt-1 pl-7 text-xs text-amber-800">
                {warning}
              </p>
            ))}
          </motion.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}
