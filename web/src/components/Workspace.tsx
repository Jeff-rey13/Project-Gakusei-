"use client";

import { AnimatePresence, motion } from "motion/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Answer, type Citation, type FileInfo } from "@/lib/api";
import { AnswerCard } from "./AnswerCard";
import { ComparePanel } from "./ComparePanel";
import { FileList } from "./FileList";

type Turn = { question: string; answer: Answer };

type Props = { onOpenCitation: (c: Citation) => void; onFilesChange: (files: FileInfo[]) => void };

export function Workspace({ onOpenCitation, onFilesChange }: Props) {
  const [files, setFiles] = useState<FileInfo[]>([]);
  useEffect(() => onFilesChange(files), [files, onFilesChange]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState<"upload" | "ask" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);

  const attempt = useCallback(async (kind: "upload" | "ask" | null, work: () => Promise<void>) => {
    setBusy(kind);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(null);
    }
  }, []);

  // Pick up files already in this session (e.g. after a page reload).
  useEffect(() => {
    api
      .files()
      .then((existing) => {
        setFiles(existing);
        setSelected(new Set(existing.map((f) => f.id)));
      })
      .catch(() => setError("Couldn't reach the server."));
  }, []);

  const upload = (list: FileList | null) =>
    attempt("upload", async () => {
      for (const file of Array.from(list ?? [])) {
        const added = await api.upload(file);
        setFiles((prev) => [...prev, added]);
        setSelected((prev) => new Set(prev).add(added.id));
      }
      if (input.current) input.current.value = "";
    });

  const remove = (id: string) =>
    attempt(null, async () => {
      await api.remove(id);
      setFiles((prev) => prev.filter((f) => f.id !== id));
      setSelected((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    });

  const removeAll = () =>
    attempt(null, async () => {
      await api.removeAll();
      setFiles([]);
      setSelected(new Set());
      setTurns([]);
    });

  const ask = (event: React.FormEvent) => {
    event.preventDefault();
    const q = question.trim();
    if (!q) return;
    void attempt("ask", async () => {
      const answer = await api.ask(q, [...selected]);
      setTurns((prev) => [{ question: q, answer }, ...prev]);
      setQuestion("");
    });
  };

  const toggle = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <div className="space-y-5">
      <section className="glass space-y-3 rounded-3xl p-4">
        <div className="flex flex-wrap items-center gap-3">
          <motion.label
            whileHover={{ y: -1 }}
            whileTap={{ scale: 0.97 }}
            className="cursor-pointer rounded-full bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-indigo-600/25 transition-colors hover:bg-indigo-700"
          >
            {busy === "upload" ? "Reading…" : "Upload files"}
            <input
              ref={input}
              type="file"
              multiple
              accept=".pdf,.docx,.txt,application/pdf,text/plain"
              className="sr-only"
              disabled={busy === "upload"}
              onChange={(e) => void upload(e.target.files)}
            />
          </motion.label>
          <span className="text-xs text-slate-600">PDF, DOCX or TXT · up to 5 files, 10 MB each, 300 pages</span>
          {files.length > 0 && (
            <button type="button" onClick={removeAll} className="ml-auto text-xs text-red-700 underline">
              Delete my files
            </button>
          )}
        </div>
        <FileList files={files} selected={selected} onToggle={toggle} onRemove={remove} />
      </section>

      <form onSubmit={ask} className="glass flex gap-2 rounded-full p-1.5">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          maxLength={500}
          placeholder={files.length ? "Ask a question about your documents" : "Upload a file to start"}
          disabled={!files.length}
          className="min-w-0 flex-1 rounded-full bg-transparent px-4 py-2 text-sm outline-none placeholder:text-slate-500"
          aria-label="Question"
        />
        <motion.button
          type="submit"
          whileTap={{ scale: 0.95 }}
          disabled={!question.trim() || !selected.size || busy === "ask"}
          className="rounded-full bg-slate-900 px-5 py-2 text-sm font-medium text-white transition-opacity disabled:opacity-40"
        >
          {busy === "ask" ? "Thinking…" : "Ask"}
        </motion.button>
      </form>

      <AnimatePresence>
        {error && (
          <motion.p
            role="alert"
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="rounded-2xl border border-red-200/70 bg-red-50/80 px-4 py-2 text-sm text-red-800"
          >
            {error}
          </motion.p>
        )}
      </AnimatePresence>

      <div className="space-y-4">
        <AnimatePresence initial={false}>
          {turns.map((turn, i) => (
            // Newest first: layout lets older answers glide down instead of jumping.
            <motion.div
              key={turns.length - i}
              layout
              initial={{ opacity: 0, y: 16, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              className="space-y-2"
            >
              <p className="px-2 text-sm font-medium text-slate-700">{turn.question}</p>
              <AnswerCard question={turn.question} answer={turn.answer} onOpenCitation={onOpenCitation} />
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      <ComparePanel files={files} />
    </div>
  );
}
