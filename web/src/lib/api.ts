// Mirrors the FastAPI response models. Requests go to /api on this origin and the
// Next server proxies them, so the session cookie stays first-party.

export type FileInfo = {
  id: string;
  name: string;
  kind: "pdf" | "docx" | "txt";
  pages: number;
  warnings: string[];
};

export type Citation = {
  number: number;
  file_id: string;
  file_name: string;
  page: number;
  quote: string;
};

export type Passage = {
  chunk_id: string;
  file_name: string;
  page: number;
  text: string;
  score: number;
};

export type AnswerStatus =
  | "answered"
  | "unverified"
  | "not_found"
  | "error"
  | "counted"
  | "needs_whole_document";

export type Answer = {
  status: AnswerStatus;
  text: string;
  citations: Citation[];
  working: Record<string, Passage[]>;
  used_method: string | null;
  cached: boolean;
  searched_for: string | null;
};

export type HistoryTurn = { question: string; answer: string };

export type Comparison = {
  identical: boolean;
  changes: { kind: "changed" | "removed" | "added"; before: string; after: string }[];
  explanation: string | null;
};

export class ApiError extends Error {}

// The hosted demo runs on a free 0.1 CPU server that sleeps, restarts and times out.
const SERVER_BUSY =
  "The free demo server is waking up or too busy for this file. Wait a minute and try a " +
  "smaller file, or run Gakusei on your own computer for full speed.";

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, { credentials: "same-origin", ...init });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const fallback = response.status >= 502 ? SERVER_BUSY : `Request failed (${response.status}).`;
    throw new ApiError(body?.detail ?? fallback);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  files: () => call<FileInfo[]>("/files"),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return call<FileInfo>("/files", { method: "POST", body: form });
  },
  remove: (id: string) => call<void>(`/files/${encodeURIComponent(id)}`, { method: "DELETE" }),
  removeAll: () => call<void>("/files", { method: "DELETE" }),
  ask: (question: string, fileIds: string[], history: HistoryTurn[]) =>
    call<Answer>("/ask", json({ question, file_ids: fileIds, history })),
  compare: (fileA: string, fileB: string) => call<Comparison>("/compare", json({ file_a: fileA, file_b: fileB })),
  contentUrl: (id: string) => `/api/files/${encodeURIComponent(id)}/content`,
};
