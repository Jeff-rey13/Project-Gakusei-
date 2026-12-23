export const DEMO_NOTICE = "Don't upload confidential or personal data. This is a demo.";

export function PrivacyPanel() {
  return (
    <section className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
      <p className="font-medium">{DEMO_NOTICE}</p>
      <details className="mt-2">
        <summary className="cursor-pointer font-medium">Where your files go</summary>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Files are held in the server&apos;s memory, tied to a random session cookie only your browser has.</li>
          <li>The text of the few passages that match your question is sent to the answer model to write the reply.</li>
          <li>Everything is deleted after 24 hours, or right away when you press &ldquo;Delete my files&rdquo;.</li>
          <li>Logs record counts and errors only, never your files or questions.</li>
          <li>For private documents, run Gakusei on your own computer with Ollama: nothing leaves your machine.</li>
        </ul>
      </details>
    </section>
  );
}
