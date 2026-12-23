"use client";

import { useState } from "react";
import type { Answer, Citation } from "@/lib/api";
import { answerToMarkdown, splitCitations } from "@/lib/markdown";
import { Disclosure } from "./Disclosure";

const METHOD_LABELS: Record<string, string> = {
  bm25: "BM25 (keywords)",
  embeddings: "Embeddings (meaning)",
  hybrid: "Hybrid (rank fusion)",
  rerank: "Hybrid + re-ranker",
};

const ACTION =
  "glass-inset rounded-full px-3 py-1 text-xs transition-colors hover:bg-white/80";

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
    <article className="space-y-3 rounded-3xl rounded-tl-md bg-white/75 p-4 shadow-sm ring-1 ring-white">
      {answer.status === "unverified" && (
        <p className="rounded-xl bg-amber-100/80 px-3 py-1.5 text-xs text-amber-900">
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
              className="mx-0.5 rounded-md bg-indigo-100/80 px-1 text-xs font-semibold text-indigo-800 transition-colors hover:bg-indigo-200"
            >
              [{part}]
            </button>
          ) : (
            <span key={i}>{typeof part === "number" ? `[${part}]` : part}</span>
          ),
        )}
      </p>

      {answer.status === "not_found" && (
        <p className="text-xs text-slate-500">
          Try a more specific question that uses words from the document, or ask for a summary.
        </p>
      )}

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
          <button type="button" onClick={copy} className={ACTION}>
            {copied ? "Copied" : "Copy with sources"}
          </button>
          <button type="button" onClick={download} className={ACTION}>
            Download .md
          </button>
        </div>
      )}

      {Object.keys(answer.working).length > 0 && (
        <Disclosure label="Show working" className="text-sm text-slate-700">
          <p className="mt-2 text-xs text-slate-600">
            Top passages from each retrieval method. The answer used{" "}
            <strong>{METHOD_LABELS[answer.used_method ?? ""] ?? answer.used_method}</strong>.
          </p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {Object.entries(answer.working).map(([method, passages]) => (
              <section
                key={method}
                className={`glass-inset rounded-2xl p-3 ${method === answer.used_method ? "ring-2 ring-inset ring-indigo-400/70" : ""}`}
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
        </Disclosure>
      )}
    </article>
  );
}
