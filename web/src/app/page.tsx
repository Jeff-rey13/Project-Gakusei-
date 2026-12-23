export const DEMO_NOTICE = "Don't upload confidential or personal data. This is a demo.";

export default function Home() {
  return (
    <main className="mx-auto max-w-2xl p-6">
      <h1 className="text-2xl font-semibold">Ask your documents</h1>
      <p className="mt-2 text-sm text-amber-700">{DEMO_NOTICE}</p>
    </main>
  );
}
