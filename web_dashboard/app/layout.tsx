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
    <html lang="en" data-scroll-behavior="smooth">
      <body>
        <Nav />
        <main className="mx-auto max-w-7xl px-5 py-6">{children}</main>
        <footer className="bg-navy text-mist text-xs">
          <div className="mx-auto max-w-7xl px-5 py-6 border-t border-gold/40">
            Residential apartments and villas only. Sources: Dubai Land Department records via Dubai Real Estate Data
            (dubairealestatedata.com) and Data Dubai (datadubai.ae); area shapes © OpenStreetMap contributors. Photograph
            credits are on the Methodology page. Not investment advice, and not endorsed by any government body.
            <div className="mt-2 text-white font-serif">Developed by Ebraam Saber</div>
          </div>
        </footer>
      </body>
    </html>
  );
}
