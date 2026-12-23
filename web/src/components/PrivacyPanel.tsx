"use client";

import { ShieldCheck } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";

export const DEMO_NOTICE = "Don't upload confidential or personal data. This is a demo.";

export function PrivacyPanel() {
  const [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-1.5 rounded-full bg-white/60 px-3 py-1.5 text-xs font-medium text-slate-700 ring-1 ring-white transition-colors hover:bg-white"
      >
        <ShieldCheck aria-hidden className="h-4 w-4 text-emerald-600" />
        <span>Where your files go</span>
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.98 }}
            className="glass-strong absolute right-0 z-20 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-2xl p-4 text-sm text-slate-700"
          >
            <ul className="list-disc space-y-1.5 pl-4">
              <li>Files are held in the server&apos;s memory, tied to a random session cookie only your browser has.</li>
              <li>The text of the few passages that match your question is sent to the answer model to write the reply.</li>
              <li>Everything is deleted after 24 hours, or right away when you press &ldquo;Delete my files&rdquo;.</li>
              <li>Logs record counts and errors only, never your files or questions.</li>
              <li>For private documents, run Gakusei on your own computer with Ollama: nothing leaves your machine.</li>
            </ul>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
