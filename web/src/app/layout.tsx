import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Stockify — Explainable PSX Risk & Direction Observatory",
  description:
    "Interactive, explainable stock risk and direction guide for the Pakistan Stock Exchange (PSX) powered by Association Rules, MIS Rare-Pattern Mining, Sequences, Decision Trees, KNN Twin Days, and K-Means.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#05080c] text-slate-100 antialiased font-sans selection:bg-emerald-500/30 selection:text-emerald-200">
        {children}
      </body>
    </html>
  );
}
