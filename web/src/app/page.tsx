import Image from "next/image";
import { App } from "@/components/App";
import { PrivacyPanel } from "@/components/PrivacyPanel";

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      <header className="flex items-center gap-4">
        <Image src="/gakusei-owl.svg" alt="Gakusei owl mascot" width={64} height={64} priority />
        <div>
          <h1 className="text-2xl font-semibold">Gakusei</h1>
          <p className="text-sm text-slate-600">Ask your documents. Every answer cites the page and quote.</p>
        </div>
      </header>
      <PrivacyPanel />
      <App />
    </main>
  );
}
