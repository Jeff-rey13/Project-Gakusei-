import type { Answer } from "./api";

/** An answer as Markdown, keeping its citation numbers and a source list. */
export function answerToMarkdown(question: string, answer: Answer): string {
  const lines = [`**Q:** ${question}`, "", answer.text];
  if (answer.citations.length) {
    lines.push("", "**Sources**", "");
    for (const c of answer.citations) {
      lines.push(`[${c.number}] ${c.file_name}, page ${c.page}: "${c.quote}"`);
    }
  }
  if (answer.status === "unverified") {
    lines.push("", "_The quotes for this answer could not be verified against the documents._");
  }
  return lines.join("\n") + "\n";
}

/** Split answer text into plain runs and citation markers like [3]. */
export function splitCitations(text: string): (string | number)[] {
  return text.split(/\[(\d+)\]/).map((part, i) => (i % 2 ? Number(part) : part)).filter((p) => p !== "");
}
