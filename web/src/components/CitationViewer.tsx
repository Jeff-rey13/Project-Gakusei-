"use client";

import { X } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { api, type Citation, type FileInfo } from "@/lib/api";
import { quoteFragments } from "@/lib/highlight";

type Props = { citation: Citation; file: FileInfo | undefined; onClose: () => void };

export function CitationViewer({ citation, file, onClose }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [marks, setMarks] = useState<{ left: number; top: number; width: number; height: number }[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const isPdf = file?.kind === "pdf";

  useEffect(() => {
    if (!isPdf) return;
    let cancelled = false;

    (async () => {
      const pdfjs = await import("pdfjs-dist");
      pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();
      const response = await fetch(api.contentUrl(citation.file_id), { credentials: "same-origin" });
      if (!response.ok) throw new Error("The file is no longer available.");
      const pdf = await pdfjs.getDocument({ data: await response.arrayBuffer() }).promise;
      const page = await pdf.getPage(citation.page);
      const target = canvas.current;
      if (cancelled || !target) return;

      // Fit the page to the panel width (capped so phones and desktops both work).
      const width = Math.min(target.parentElement?.clientWidth ?? 600, 800);
      const viewport = page.getViewport({ scale: width / page.getViewport({ scale: 1 }).width });
      target.width = viewport.width;
      target.height = viewport.height;
      await page.render({ canvas: target, viewport }).promise;

      const items = (await page.getTextContent()).items.filter((item) => "str" in item);
      const hits = quoteFragments(
        items.map((item) => item.str),
        citation.quote,
      );
      if (cancelled) return;
      setMarks(
        hits.map((i) => {
          const item = items[i];
          const [, , , d, x, y] = pdfjs.Util.transform(viewport.transform, item.transform);
          const height = Math.abs(d) || item.height * viewport.scale;
          return { left: x, top: y - height, width: item.width * viewport.scale, height };
        }),
      );
      if (!hits.length) setProblem("Couldn't locate the exact words on the page image; the page is shown below.");
    })().catch((e: unknown) => !cancelled && setProblem(e instanceof Error ? e.message : "Couldn't open the PDF."));

    return () => {
      cancelled = true;
    };
  }, [citation, isPdf]);

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-3">
      <div className="flex items-start gap-3 rounded-2xl bg-white/70 p-3 ring-1 ring-white">
        <p className="min-w-0 flex-1 text-sm">
          <strong className="block truncate">
            [{citation.number}] {citation.file_name} · page {citation.page}
          </strong>
          <q className="text-slate-700">{citation.quote}</q>
        </p>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close page"
          className="rounded-full p-1 text-slate-500 transition-colors hover:bg-white hover:text-slate-900"
        >
          <X aria-hidden className="h-4 w-4" />
        </button>
      </div>
      {problem && <p className="text-xs text-amber-700">{problem}</p>}
      {isPdf ? (
        <div className="relative">
          <canvas ref={canvas} className="max-w-full rounded-xl bg-white shadow-md" />
          {marks.map((m, i) => (
            <motion.span
              key={i}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.15 + i * 0.03 }}
              className="pointer-events-none absolute rounded-sm bg-yellow-300/50"
              style={{ left: m.left, top: m.top, width: m.width, height: m.height }}
            />
          ))}
        </div>
      ) : (
        <p className="text-xs text-slate-500">
          Page previews are available for PDFs; this quote was checked against the file&apos;s text.
        </p>
      )}
    </motion.div>
  );
}
