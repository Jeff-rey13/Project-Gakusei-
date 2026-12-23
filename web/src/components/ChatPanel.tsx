"use client";

import { ArrowUp, MessagesSquare } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import type { Citation } from "@/lib/api";
import type { Notebook } from "@/lib/useNotebook";
import { AnswerCard } from "./AnswerCard";
import { Panel } from "./Panel";
import { DEMO_NOTICE } from "./PrivacyPanel";

// The first two take the overview route on the server; the third shows a counting question.
const SUGGESTIONS = ["Summarise my sources", "What are the main points?", "Which sources do I have?"];

type Props = { notebook: Notebook; onOpenCitation: (c: Citation) => void; className: string };

function Owl() {
  return (
    <Image
      src="/gakusei-owl.svg"
      alt=""
      width={32}
      height={32}
      className="h-8 w-8 shrink-0 rounded-full bg-white shadow-sm ring-1 ring-white"
    />
  );
}

export function ChatPanel({ notebook, onOpenCitation, className }: Props) {
  const { files, selected, turns, pending, error, ask } = notebook;
  const [question, setQuestion] = useState("");
  const thread = useRef<HTMLDivElement>(null);
  const sources = selected.size;

  // Keep the newest message in view, the way a chat does.
  useEffect(() => {
    const el = thread.current;
    if (el && (turns.length || pending)) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [turns.length, pending]);

  const send = (q: string) => {
    const text = q.trim();
    if (!text || !sources || pending) return;
    setQuestion("");
    void ask(text);
  };

  return (
    <Panel
      title="Chat"
      icon={MessagesSquare}
      className={className}
      action={
        files.length > 0 && (
          <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
            {sources} of {files.length} {files.length === 1 ? "source" : "sources"}
          </span>
        )
      }
    >
      <div ref={thread} className="min-h-0 flex-1 space-y-5 overflow-y-auto px-4 py-5">
        {!turns.length && !pending && (
          <div className="mx-auto flex max-w-md flex-col items-center gap-3 pt-6 text-center">
            <Image src="/gakusei-owl.svg" alt="Gakusei owl mascot" width={88} height={88} priority className="rounded-3xl" />
            <h3 className="bg-linear-to-r from-indigo-600 via-violet-600 to-amber-500 bg-clip-text text-xl font-semibold text-transparent">
              {files.length ? "What would you like to know?" : "Add a source to get started"}
            </h3>
            <p className="text-sm text-slate-600">
              {files.length
                ? "Every answer cites the page and quotes it word for word. Specific questions work best, and if the answer isn't in your sources, Gakusei says so."
                : "Add a PDF, DOCX or TXT file under Sources, then ask questions about it in plain English."}
            </p>
            {files.length > 0 && (
              <div className="flex flex-wrap justify-center gap-2 pt-1">
                {SUGGESTIONS.map((s) => (
                  <motion.button
                    key={s}
                    type="button"
                    whileHover={{ y: -2 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={() => send(s)}
                    className="glass-inset rounded-full px-3 py-1.5 text-xs text-slate-700 hover:bg-white/80"
                  >
                    {s}
                  </motion.button>
                ))}
              </div>
            )}
          </div>
        )}

        <AnimatePresence initial={false}>
          {turns.map((turn) => (
            <motion.div
              key={turn.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-5"
            >
              <Question text={turn.question} />
              <div className="flex items-start gap-3">
                <Owl />
                <div className="min-w-0 flex-1">
                  <AnswerCard question={turn.question} answer={turn.answer} onOpenCitation={onOpenCitation} />
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {pending && (
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">
            <Question text={pending} />
            <div className="flex items-center gap-3">
              <Owl />
              <span className="flex items-center gap-1 rounded-2xl bg-white/70 px-4 py-3" aria-label="Reading your sources">
                {[0, 1, 2].map((i) => (
                  <motion.span
                    key={i}
                    className="h-1.5 w-1.5 rounded-full bg-indigo-500"
                    animate={{ opacity: [0.3, 1, 0.3], y: [0, -3, 0] }}
                    transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.15 }}
                  />
                ))}
              </span>
            </div>
          </motion.div>
        )}

        {error && (
          <p role="alert" className="rounded-2xl border border-red-200/70 bg-red-50/80 px-4 py-2 text-sm text-red-800">
            {error}
          </p>
        )}
      </div>

      <div className="border-t border-white/60 p-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(question);
          }}
          className="flex items-center gap-2 rounded-full bg-white/80 p-1.5 pl-4 shadow-sm ring-1 ring-slate-200/70 focus-within:ring-2 focus-within:ring-indigo-400"
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            maxLength={500}
            placeholder={files.length ? "Ask about your sources…" : "Add a source to start"}
            disabled={!files.length}
            className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-slate-400"
            aria-label="Question"
          />
          <motion.button
            type="submit"
            whileTap={{ scale: 0.9 }}
            disabled={!question.trim() || !sources || !!pending}
            aria-label="Ask"
            className="grid h-9 w-9 place-items-center rounded-full bg-linear-to-br from-indigo-500 to-violet-600 text-white shadow-md shadow-indigo-500/30 transition-opacity disabled:opacity-30"
          >
            <ArrowUp aria-hidden className="h-4 w-4" />
          </motion.button>
        </form>
        <p className="mt-2 text-center text-[11px] text-slate-500">{DEMO_NOTICE}</p>
      </div>
    </Panel>
  );
}

function Question({ text }: { text: string }) {
  return (
    <div className="flex justify-end">
      <p className="max-w-[85%] rounded-3xl rounded-br-md bg-linear-to-br from-indigo-500 to-violet-600 px-4 py-2.5 text-sm text-white shadow-md shadow-indigo-500/20">
        {text}
      </p>
    </div>
  );
}
