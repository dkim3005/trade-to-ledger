import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Trade-to-Ledger",
  description: "Trade capture to double-entry accounting",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">{children}</div>
      </body>
    </html>
  );
}
