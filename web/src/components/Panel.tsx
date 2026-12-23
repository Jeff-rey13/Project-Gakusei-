import type { LucideIcon } from "lucide-react";

type Props = { title: string; icon: LucideIcon; action?: React.ReactNode; className?: string; children: React.ReactNode };

export function Panel({ title, icon: Icon, action, className = "", children }: Props) {
  return (
    <section className={`panel min-h-0 flex-col overflow-hidden rounded-3xl ${className}`}>
      <header className="flex items-center gap-2 border-b border-line px-4 py-3">
        <Icon aria-hidden className="h-4 w-4 text-brand" />
        <h2 className="text-sm font-semibold tracking-tight">{title}</h2>
        <div className="ml-auto">{action}</div>
      </header>
      {children}
    </section>
  );
}
