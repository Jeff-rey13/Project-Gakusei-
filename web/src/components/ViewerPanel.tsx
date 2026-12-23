"use client";

import { BookOpen, FileSearch, GitCompare } from "lucide-react";
import type { Citation, FileInfo } from "@/lib/api";
import { CitationViewer } from "./CitationViewer";
import { ComparePanel } from "./ComparePanel";
import { Panel } from "./Panel";

export type ViewerTab = "page" | "compare";

type Props = {
  files: FileInfo[];
  citation: Citation | null;
  tab: ViewerTab;
  onTab: (tab: ViewerTab) => void;
  onClose: () => void;
  className: string;
};

export function ViewerPanel({ files, citation, tab, onTab, onClose, className }: Props) {
  const tabs = [
    { id: "page", label: "Page", icon: FileSearch },
    { id: "compare", label: "Compare", icon: GitCompare },
  ] as const;

  return (
    <Panel
      title="Viewer"
      icon={BookOpen}
      className={className}
      action={
        <div role="tablist" className="flex rounded-full bg-sunken p-0.5 ring-1 ring-line">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={tab === id}
              onClick={() => onTab(id)}
              className={`flex items-center gap-1 rounded-full px-2.5 py-1 text-xs transition-colors ${
                tab === id ? "bg-brand text-brand-ink" : "text-muted hover:text-ink"
              }`}
            >
              <Icon aria-hidden className="h-3.5 w-3.5" />
              {label}
            </button>
          ))}
        </div>
      }
    >
      <div className="min-h-0 flex-1 overflow-y-auto p-3">
        {tab === "compare" ? (
          <ComparePanel files={files} />
        ) : citation ? (
          <CitationViewer
            key={`${citation.file_id}:${citation.page}:${citation.quote}`}
            citation={citation}
            file={files.find((f) => f.id === citation.file_id)}
            onClose={onClose}
          />
        ) : (
          <div className="flex flex-col items-center gap-2 px-4 pt-10 text-center">
            <FileSearch aria-hidden className="h-8 w-8 text-faint" />
            <p className="text-sm font-medium text-ink">Click a citation to see its page</p>
            <p className="text-xs text-muted">The quoted words are highlighted on the original PDF page.</p>
          </div>
        )}
      </div>
    </Panel>
  );
}
