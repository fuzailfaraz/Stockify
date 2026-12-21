import type { Metadata } from "next";
import "./globals.css";
import "./motion.css";

export const metadata: Metadata = {
  title: "Stockify — PSX Market Observatory",
  description:
    "Explore risk, direction, price history and model evidence for the KSE100 and 20 Pakistan Stock Exchange companies.",
  icons: { icon: "/mark.svg" },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
