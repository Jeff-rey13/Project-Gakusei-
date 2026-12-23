import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Ask your documents",
  description: "Ask questions about your files and get answers that cite the exact page and quote.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
