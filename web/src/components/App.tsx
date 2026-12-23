"use client";

import { useState } from "react";
import type { Citation, FileInfo } from "@/lib/api";
import { CitationViewer } from "./CitationViewer";
import { Workspace } from "./Workspace";

export function App() {
  const [citation, setCitation] = useState<Citation | null>(null);
  const [files, setFiles] = useState<FileInfo[]>([]);
  return (
    <>
      <Workspace onOpenCitation={setCitation} onFilesChange={setFiles} />
      {citation && (
        <CitationViewer
          citation={citation}
          file={files.find((f) => f.id === citation.file_id)}
          onClose={() => setCitation(null)}
        />
      )}
    </>
  );
}
