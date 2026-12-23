"use client";

import { Library, Loader2, Upload } from "lucide-react";
import { useRef, useState } from "react";
import type { Notebook } from "@/lib/useNotebook";
import { FileList } from "./FileList";
import { Panel } from "./Panel";

export function SourcesPanel({ notebook, className }: { notebook: Notebook; className: string }) {
  const { files, selected, uploading, uploadError, upload, remove, removeAll, toggle, selectAll } = notebook;
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const allOn = files.length > 0 && selected.size === files.length;

  const take = (list: FileList | null) => {
    if (list?.length) void upload(list);
    if (input.current) input.current.value = "";
  };

  return (
    <Panel
      title="Sources"
      icon={Library}
      className={className}
      action={
        files.length > 0 && (
          <button
            type="button"
            onClick={() => {
              if (window.confirm("Delete all your files and answers from the server? This can't be undone.")) void removeAll();
            }}
            className="text-xs text-danger hover:underline"
          >
            Delete my files
          </button>
        )
      }
    >
      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto p-3">
        <label
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            take(e.dataTransfer.files);
          }}
          className={`flex cursor-pointer flex-col items-center gap-1 rounded-2xl border-2 border-dashed px-4 py-5 text-center transition-colors ${
            dragging ? "border-brand bg-sunken" : "border-muted/35 hover:border-brand/50 hover:bg-sunken"
          }`}
        >
          {uploading ? (
            <Loader2 aria-hidden className="h-6 w-6 animate-spin text-brand" />
          ) : (
            <Upload aria-hidden className="h-6 w-6 text-brand" />
          )}
          <span className="text-sm font-medium">{uploading ? "Reading…" : "Add sources"}</span>
          <span className="text-xs text-muted">Drop or browse · PDF, DOCX, TXT</span>
          <span className="text-xs text-faint">Up to 5 files, 10 MB each, 300 pages</span>
          <input
            ref={input}
            type="file"
            multiple
            accept=".pdf,.docx,.txt,application/pdf,text/plain"
            className="sr-only"
            disabled={uploading}
            onChange={(e) => take(e.target.files)}
          />
        </label>

        {uploadError && (
          <p role="alert" className="rounded-2xl border border-danger/30 bg-danger/10 px-3 py-2 text-xs text-danger">
            {uploadError}
          </p>
        )}

        {files.length > 1 && (
          <label className="flex items-center gap-2 px-3 text-xs text-muted">
            <input
              type="checkbox"
              className="h-4 w-4 accent-[var(--brand)]"
              checked={allOn}
              onChange={() => selectAll(!allOn)}
            />
            Select all sources
          </label>
        )}
        <FileList files={files} selected={selected} onToggle={toggle} onRemove={remove} />
      </div>
    </Panel>
  );
}
