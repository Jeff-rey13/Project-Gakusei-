"use client";

import { BookOpen, Library, MessagesSquare } from "lucide-react";
import { MotionConfig } from "motion/react";
import Image from "next/image";
import { useState } from "react";
import type { Citation } from "@/lib/api";
import { useNotebook } from "@/lib/useNotebook";
import { Backdrop } from "./Backdrop";
import { ChatPanel } from "./ChatPanel";
import { PrivacyPanel } from "./PrivacyPanel";
import { SourcesPanel } from "./SourcesPanel";
import { ViewerPanel, type ViewerTab } from "./ViewerPanel";

type Pane = "sources" | "chat" | "viewer";

const PANES = [
  { id: "sources", label: "Sources", icon: Library },
  { id: "chat", label: "Chat", icon: MessagesSquare },
  { id: "viewer", label: "Viewer", icon: BookOpen },
] as const;

export function App() {
  const notebook = useNotebook();
  const [citation, setCitation] = useState<Citation | null>(null);
  const [viewerTab, setViewerTab] = useState<ViewerTab>("page");
  // Phones show one pane at a time; from lg up all three sit side by side.
  const [pane, setPane] = useState<Pane>("chat");
  const show = (id: Pane) => `${pane === id ? "flex" : "hidden"} lg:flex`;

  const openCitation = (c: Citation) => {
    setCitation(c);
    setViewerTab("page");
    setPane("viewer");
  };

  return (
    // "user" turns movement off for anyone who asked their OS to reduce motion.
    <MotionConfig reducedMotion="user" transition={{ type: "spring", stiffness: 380, damping: 32 }}>
      <Backdrop />
      <div className="relative z-10 flex h-dvh flex-col">
        <header className="flex items-center gap-3 px-4 py-3">
          <Image src="/gakusei-owl.svg" alt="Gakusei owl mascot" width={40} height={40} priority className="rounded-xl" />
          <div className="min-w-0">
            <h1 translate="no" className="text-lg leading-tight font-semibold tracking-tight">Gakusei</h1>
            <p className="hidden text-xs text-muted sm:block">Answers from your documents, with the page and quote.</p>
          </div>
          <div className="ml-auto">
            <PrivacyPanel />
          </div>
        </header>

        <main className="grid min-h-0 flex-1 gap-3 px-3 pb-3 lg:grid-cols-[18rem_minmax(0,1fr)_26rem]">
          <SourcesPanel notebook={notebook} className={show("sources")} />
          <ChatPanel notebook={notebook} onOpenCitation={openCitation} className={show("chat")} />
          <ViewerPanel
            files={notebook.files}
            citation={citation}
            tab={viewerTab}
            onTab={setViewerTab}
            onClose={() => setCitation(null)}
            className={show("viewer")}
          />
        </main>

        <nav className="panel mx-3 mb-3 grid grid-cols-3 rounded-full p-1 lg:hidden" aria-label="Panels">
          {PANES.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              aria-current={pane === id}
              onClick={() => setPane(id)}
              className={`flex items-center justify-center gap-1.5 rounded-full py-2 text-xs font-medium transition-colors ${
                pane === id ? "bg-brand text-brand-ink" : "text-muted"
              }`}
            >
              <Icon aria-hidden className="h-4 w-4" />
              {label}
              {id === "sources" && notebook.files.length > 0 && <span className="opacity-70">{notebook.files.length}</span>}
            </button>
          ))}
        </nav>
      </div>
    </MotionConfig>
  );
}
