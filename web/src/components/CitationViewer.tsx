"use client";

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

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <motion.div
      role="dialog"
      aria-label="Citation"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={(e) => e.target === e.currentTarget && onClose()}
      className="fixed inset-0 z-10 flex items-end bg-slate-900/25 backdrop-blur-sm sm:items-center"
    >
      <motion.div
        initial={{ opacity: 0, y: 40, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 40, scale: 0.97 }}
        className="glass-strong mx-auto max-h-[90vh] w-full max-w-3xl overflow-auto rounded-t-3xl p-5 sm:rounded-3xl"
      >
        <div className="mb-3 flex items-start gap-4">
          <p className="flex-1 text-sm">
            <strong>
              [{citation.number}] {citation.file_name}, page {citation.page}
            </strong>
            <br />
            <q className="text-slate-700">{citation.quote}</q>
          </p>
          <button type="button" onClick={onClose} className="glass-inset rounded-full px-3 py-1 text-sm">
            Close
          </button>
        </div>
        {problem && <p className="mb-2 text-xs text-amber-700">{problem}</p>}
        {isPdf ? (
          <div className="relative">
            <canvas ref={canvas} className="max-w-full rounded-xl shadow-md" />
            {marks.map((m, i) => (
              <span
                key={i}
                className="pointer-events-none absolute rounded-sm bg-yellow-300/50"
                style={{ left: m.left, top: m.top, width: m.width, height: m.height }}
              />
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500">Page previews are available for PDFs; this quote was checked against the file&apos;s text.</p>
        )}
      </motion.div>
    </motion.div>
  );
}
