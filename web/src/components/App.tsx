"use client";

import { useState } from "react";
import type { Citation } from "@/lib/api";
import { Workspace } from "./Workspace";

export function App() {
  const [citation, setCitation] = useState<Citation | null>(null);
  return (
    <>
      <Workspace onOpenCitation={setCitation} />
      {citation && (
        <div role="dialog" aria-label="Citation" className="fixed inset-x-0 bottom-0 border-t bg-white p-4 shadow-lg">
          <div className="mx-auto flex max-w-3xl items-start gap-4">
            <p className="flex-1 text-sm">
              <strong>
                {citation.file_name}, page {citation.page}
              </strong>
              <br />
              <q>{citation.quote}</q>
            </p>
            <button type="button" onClick={() => setCitation(null)} className="text-sm underline">
              Close
            </button>
          </div>
        </div>
      )}
    </>
  );
}
