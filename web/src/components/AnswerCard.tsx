"use client";

import { useState } from "react";
import type { Answer, Citation } from "@/lib/api";
import { answerToMarkdown, splitCitations } from "@/lib/markdown";

const METHOD_LABELS: Record<string, string> = {
  bm25: "BM25 (keywords)",
  embeddings: "Embeddings (meaning)",
  hybrid: "Hybrid (rank fusion)",
  rerank: "Hybrid + re-ranker",
};

type Props = {
  question: string;
  answer: Answer;
  onOpenCitation: (citation: Citation) => void;
};

export function AnswerCard({ question, answer, onOpenCitation }: Props) {
  const [copied, setCopied] = useState(false);
  const byNumber = new Map(answer.citations.map((c) => [c.number, c]));
  const markdown = answerToMarkdown(question, answer);

  async function copy() {
    await navigator.clipboard.writeText(markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  function download() {
    const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: "gakusei-answer.md" });
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <article className="space-y-3 rounded-lg border border-slate-200 p-4">
      {answer.status === "unverified" && (
        <p className="rounded bg-amber-100 px-2 py-1 text-xs text-amber-900">
          The quotes for this answer couldn&apos;t be found word for word in your documents, so its citations were removed.
          Treat it with care.
        </p>
      )}
      <p className="leading-relaxed">
        {splitCitations(answer.text).map((part, i) =>
          typeof part === "number" && byNumber.has(part) ? (
            <button
              key={i}
              type="button"
              onClick={() => onOpenCitation(byNumber.get(part)!)}
              className="mx-0.5 rounded bg-indigo-100 px-1 text-xs font-semibold text-indigo-800 hover:bg-indigo-200"
            >
              [{part}]
            </button>
          ) : (
            <span key={i}>{typeof part === "number" ? `[${part}]` : part}</span>
          ),
        )}
      </p>

      {answer.citations.length > 0 && (
        <ol className="space-y-1 text-sm">
          {answer.citations.map((c) => (
            <li key={c.number}>
              <button type="button" onClick={() => onOpenCitation(c)} className="text-left hover:underline">
                <span className="font-semibold">[{c.number}]</span> {c.file_name}, page {c.page}:{" "}
                <q className="text-slate-600">{c.quote}</q>
              </button>
            </li>
          ))}
        </ol>
      )}

      {(answer.status === "answered" || answer.status === "unverified") && (
        <div className="flex gap-2">
          <button type="button" onClick={copy} className="rounded border px-2 py-1 text-xs hover:bg-slate-50">
            {copied ? "Copied" : "Copy with sources"}
          </button>
          <button type="button" onClick={download} className="rounded border px-2 py-1 text-xs hover:bg-slate-50">
            Download .md
          </button>
        </div>
      )}

      {Object.keys(answer.working).length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-slate-600">Show working</summary>
          <p className="mt-2 text-xs text-slate-500">
            Top passages from each retrieval method. The answer used{" "}
            <strong>{METHOD_LABELS[answer.used_method ?? ""] ?? answer.used_method}</strong>.
          </p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {Object.entries(answer.working).map(([method, passages]) => (
              <section
                key={method}
                className={`rounded border p-2 ${method === answer.used_method ? "border-indigo-400" : "border-slate-200"}`}
              >
                <h4 className="text-xs font-semibold">{METHOD_LABELS[method] ?? method}</h4>
                <ol className="mt-1 space-y-2">
                  {passages.map((p) => (
                    <li key={p.chunk_id} className="text-xs">
                      <span className="text-slate-500">
                        {p.file_name} p. {p.page} · score {p.score.toFixed(3)}
                      </span>
                      <p className="line-clamp-3 text-slate-700">{p.text}</p>
                    </li>
                  ))}
                </ol>
              </section>
            ))}
          </div>
        </details>
      )}
    </article>
  );
}
