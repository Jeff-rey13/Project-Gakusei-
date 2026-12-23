"use client";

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
    <div className="space-y-6">
      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <label className="cursor-pointer rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700">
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
          </label>
          <span className="text-xs text-slate-500">PDF, DOCX or TXT · up to 5 files, 10 MB each, 300 pages</span>
          {files.length > 0 && (
            <button type="button" onClick={removeAll} className="ml-auto text-xs text-red-700 underline">
              Delete my files
            </button>
          )}
        </div>
        <FileList files={files} selected={selected} onToggle={toggle} onRemove={remove} />
      </section>

      <form onSubmit={ask} className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          maxLength={500}
          placeholder={files.length ? "Ask a question about your documents" : "Upload a file to start"}
          disabled={!files.length}
          className="min-w-0 flex-1 rounded border px-3 py-2 text-sm"
          aria-label="Question"
        />
        <button
          type="submit"
          disabled={!question.trim() || !selected.size || busy === "ask"}
          className="rounded bg-slate-800 px-4 py-2 text-sm text-white disabled:opacity-40"
        >
          {busy === "ask" ? "Thinking…" : "Ask"}
        </button>
      </form>

      {error && (
        <p role="alert" className="rounded bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </p>
      )}

      <div className="space-y-4">
        {turns.map((turn, i) => (
          <div key={turns.length - i} className="space-y-2">
            <p className="text-sm font-medium text-slate-700">{turn.question}</p>
            <AnswerCard question={turn.question} answer={turn.answer} onOpenCitation={onOpenCitation} />
          </div>
        ))}
      </div>

      <ComparePanel files={files} />
    </div>
  );
}
