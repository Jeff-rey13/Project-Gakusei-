import Image from "next/image";
import { App } from "@/components/App";
import { PrivacyPanel } from "@/components/PrivacyPanel";

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl space-y-5 px-4 py-6 sm:py-10">
      <header className="glass flex items-center gap-4 rounded-3xl px-5 py-4">
        <Image src="/gakusei-owl.svg" alt="Gakusei owl mascot" width={64} height={64} priority className="rounded-2xl" />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Gakusei</h1>
          <p className="text-sm text-slate-600">Ask your documents. Every answer cites the page and quote.</p>
        </div>
      </header>
      <PrivacyPanel />
      <App />
    </main>
  );
}
