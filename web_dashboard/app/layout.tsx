import type { Metadata } from "next";
import type { ReactNode } from "react";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";
import Nav from "@/components/Nav";

export const metadata: Metadata = {
  title: "Dubai Real Estate Market Intelligence",
  description: "Residential sale, rent and investment indicators for Dubai. Developed by Ebraam Saber.",
  authors: [{ name: "Ebraam Saber" }],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Nav />
        <main className="mx-auto max-w-7xl px-5 py-7">{children}</main>
        <footer className="mx-auto max-w-7xl px-5 pb-8 text-xs text-muted border-t border-line pt-4">
          Residential apartments and villas only. Sources: Dubai Land Department open data, via Dubai Real Estate Data
          (dubairealestatedata.com) and Data Dubai (datadubai.ae); boundaries © OpenStreetMap contributors. Not investment
          advice, and not endorsed by any government body. Developed by Ebraam Saber.
        </footer>
      </body>
    </html>
  );
}
