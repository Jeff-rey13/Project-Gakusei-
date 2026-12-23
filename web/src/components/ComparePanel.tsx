"use client";

import { useState } from "react";
import { api, type Comparison, type FileInfo } from "@/lib/api";

export function ComparePanel({ files }: { files: FileInfo[] }) {
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [result, setResult] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (files.length < 2) return null;

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.compare(a, b));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Comparison failed.");
    } finally {
      setBusy(false);
    }
  }

  const select = (value: string, onChange: (v: string) => void, label: string) => (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="min-w-0 flex-1 rounded border px-2 py-1 text-sm"
    >
      <option value="">{label}</option>
      {files.map((f) => (
        <option key={f.id} value={f.id}>
          {f.name}
        </option>
      ))}
    </select>
  );

  return (
    <details className="rounded-lg border border-slate-200 p-4">
      <summary className="cursor-pointer font-medium">Compare two documents</summary>
      <div className="mt-3 flex flex-wrap gap-2">
        {select(a, setA, "First document")}
        {select(b, setB, "Second document")}
        <button
          type="button"
          disabled={!a || !b || a === b || busy}
          onClick={run}
          className="rounded bg-slate-800 px-3 py-1 text-sm text-white disabled:opacity-40"
        >
          {busy ? "Comparing…" : "Compare"}
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-red-700">{error}</p>}
      {result && (
        <div className="mt-3 space-y-2 text-sm">
          {result.explanation && <p>{result.explanation}</p>}
          {result.changes.slice(0, 20).map((c, i) => (
            <div key={i} className="rounded bg-slate-50 p-2 font-mono text-xs">
              <span className="font-sans font-semibold capitalize">{c.kind}</span>
              {c.before && <p className="text-red-700">− {c.before}</p>}
              {c.after && <p className="text-green-700">+ {c.after}</p>}
            </div>
          ))}
          {result.changes.length > 20 && (
            <p className="text-xs text-slate-500">…and {result.changes.length - 20} more changes.</p>
          )}
        </div>
      )}
    </details>
  );
}
