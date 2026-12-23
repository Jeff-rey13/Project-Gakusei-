"use client";

import { FileText, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import type { FileInfo } from "@/lib/api";

type Props = {
  files: FileInfo[];
  selected: Set<string>;
  onToggle: (id: string) => void;
  onRemove: (id: string) => void;
};

export function FileList({ files, selected, onToggle, onRemove }: Props) {
  if (!files.length) return <p className="px-3 text-center text-xs text-slate-500">Sources you add appear here.</p>;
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
              <FileText aria-hidden className="h-4 w-4 shrink-0 text-rose-500" />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-medium">{file.name}</span>
                <span className="block text-[11px] text-slate-500">
                  {file.kind.toUpperCase()} · {file.pages} {file.pages === 1 ? "page" : "pages"}
                </span>
              </span>
              <button
                type="button"
                onClick={() => onRemove(file.id)}
                aria-label={`Remove ${file.name}`}
                className="rounded-full p-1 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-700"
              >
                <X aria-hidden className="h-3.5 w-3.5" />
              </button>
            </div>
            {file.warnings.map((warning) => (
              <p key={warning} className="mt-1 pl-14 text-[11px] text-amber-800">
                {warning}
              </p>
            ))}
          </motion.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}
