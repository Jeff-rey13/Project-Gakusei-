"use client";

import { AnimatePresence, MotionConfig } from "motion/react";
import { useState } from "react";
import type { Citation, FileInfo } from "@/lib/api";
import { CitationViewer } from "./CitationViewer";
import { Workspace } from "./Workspace";

export function App() {
  const [citation, setCitation] = useState<Citation | null>(null);
  const [files, setFiles] = useState<FileInfo[]>([]);
  return (
    // "user" turns movement off for anyone who asked their OS to reduce motion.
    <MotionConfig reducedMotion="user" transition={{ type: "spring", stiffness: 380, damping: 32 }}>
      <Workspace onOpenCitation={setCitation} onFilesChange={setFiles} />
      <AnimatePresence>
        {citation && (
          <CitationViewer
            key={`${citation.file_id}:${citation.number}`}
            citation={citation}
            file={files.find((f) => f.id === citation.file_id)}
            onClose={() => setCitation(null)}
          />
        )}
      </AnimatePresence>
    </MotionConfig>
  );
}
