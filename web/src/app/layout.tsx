import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Gakusei",
  description: "Ask your documents. Get answers that cite the exact page and quote.",
  icons: { icon: "/gakusei-owl.svg" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
