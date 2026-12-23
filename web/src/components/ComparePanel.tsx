"use client";

import { useState } from "react";
import { api, type Comparison, type FileInfo } from "@/lib/api";

export function ComparePanel({ files }: { files: FileInfo[] }) {
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [result, setResult] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (files.length < 2)
    return (
      <p className="px-2 pt-6 text-center text-sm text-muted">
        Add two sources to compare them. Differences are found by a real text diff; the model only explains them.
      </p>
    );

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
      className="min-w-0 flex-1 rounded-full border border-line bg-sunken px-3 py-1.5 text-sm text-ink"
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
    <div>
      <div className="flex flex-wrap gap-2">
        {select(a, setA, "First document")}
        {select(b, setB, "Second document")}
        <button
          type="button"
          disabled={!a || !b || a === b || busy}
          onClick={run}
          className="rounded-full bg-brand px-4 py-1.5 text-sm text-brand-ink transition-opacity disabled:opacity-40"
        >
          {busy ? "Comparing…" : "Compare"}
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-danger">{error}</p>}
      {result && (
        <div className="mt-3 space-y-2 text-sm">
          {result.explanation && <p>{result.explanation}</p>}
          {result.changes.slice(0, 20).map((c, i) => (
            <div key={i} className="border border-line bg-sunken rounded-xl p-2 font-mono text-xs">
              <span className="font-sans font-semibold capitalize">{c.kind}</span>
              {c.before && <p className="text-danger">− {c.before}</p>}
              {c.after && <p className="text-emerald-700 dark:text-emerald-400">+ {c.after}</p>}
            </div>
          ))}
          {result.changes.length > 20 && (
            <p className="text-xs text-muted">…and {result.changes.length - 20} more changes.</p>
          )}
        </div>
      )}
    </div>
  );
}
