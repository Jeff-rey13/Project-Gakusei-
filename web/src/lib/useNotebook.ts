"use client";

import { useCallback, useEffect, useState } from "react";
import { api, type Answer, type FileInfo } from "./api";

export type Turn = { id: number; question: string; answer: Answer };

// Enough context for "explain that" without sending the whole chat every time.
const HISTORY_TURNS = 3;

/** Everything the three panels share: the session's files, which are searched, and the chat. */
export function useNotebook() {
  const [files, setFiles] = useState<FileInfo[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Upload problems show beside the file list, not in the chat.
  const [uploadError, setUploadError] = useState<string | null>(null);

  const attempt = useCallback(async (work: () => Promise<void>) => {
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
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

  const upload = async (list: FileList | File[]) => {
    setUploading(true);
    setUploadError(null);
    try {
      for (const file of Array.from(list)) {
        try {
          const added = await api.upload(file);
          setFiles((prev) => [...prev, added]);
          setSelected((prev) => new Set(prev).add(added.id));
        } catch (e) {
          setUploadError(`${file.name}: ${e instanceof Error ? e.message : "upload failed."}`);
        }
      }
    } finally {
      setUploading(false);
    }
  };

  const remove = (id: string) =>
    attempt(async () => {
      await api.remove(id);
      setFiles((prev) => prev.filter((f) => f.id !== id));
      setSelected((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    });

  const removeAll = () =>
    attempt(async () => {
      await api.removeAll();
      setFiles([]);
      setSelected(new Set());
      setTurns([]);
    });

  const ask = (question: string) =>
    attempt(async () => {
      setPending(question);
      try {
        const history = turns
          .slice(-HISTORY_TURNS)
          .map((t) => ({ question: t.question, answer: t.answer.text }));
        const answer = await api.ask(question, [...selected], history);
        setTurns((prev) => [...prev, { id: prev.length, question, answer }]);
      } finally {
        setPending(null);
      }
    });

  const toggle = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const selectAll = (on: boolean) => setSelected(new Set(on ? files.map((f) => f.id) : []));

  return { files, selected, turns, pending, uploading, error, uploadError, upload, remove, removeAll, ask, toggle, selectAll };
}

export type Notebook = ReturnType<typeof useNotebook>;
