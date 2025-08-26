import "./globals.css";
import type { Metadata } from "next";
import { Merriweather, Inter } from "next/font/google";

const serif = Merriweather({
  weight: ["300", "400", "700"],
  subsets: ["latin"],
  variable: "--font-serif",
  display: "swap",
});
const sans = Inter({
  weight: ["400", "600"],
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Hangi Kitap?",
  description: "Düşünmeye alan açan kitap önerileri.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr" className={`${serif.variable} ${sans.variable}`}>
      <body>
        <div className="shell">
          <header className="topbar">
            <div className="brand">
              <span className="brand-icon" aria-hidden>▢</span>
              <span>Hangi Kitap?</span>
            </div>
          </header>
          <main className="content">{children}</main>
          <footer className="footer">Bilgiye saygı, okura alan. </footer>
        </div>
      </body>
    </html>
  );
}
