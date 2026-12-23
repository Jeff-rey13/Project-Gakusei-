import Image from "next/image";

export const DEMO_NOTICE = "Don't upload confidential or personal data. This is a demo.";

export default function Home() {
  return (
    <main className="mx-auto max-w-2xl p-6">
      <header className="flex items-center gap-4">
        <Image src="/gakusei-owl.svg" alt="Gakusei owl mascot" width={64} height={64} priority />
        <div>
          <h1 className="text-2xl font-semibold">Gakusei</h1>
          <p className="text-sm text-slate-600">Ask your documents</p>
        </div>
      </header>
      <p className="mt-4 text-sm text-amber-700">{DEMO_NOTICE}</p>
    </main>
  );
}
