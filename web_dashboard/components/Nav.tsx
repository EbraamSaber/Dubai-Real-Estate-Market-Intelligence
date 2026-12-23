"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  ["/", "Overview"], ["/explorer/", "Map Explorer"], ["/sales/", "Sales"], ["/rentals/", "Rentals"],
  ["/investment/", "Opportunities"], ["/compare/", "Compare"], ["/forecast/", "Forecast & Risk"], ["/methodology/", "Methodology"],
];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-30 bg-navy text-white border-b border-white/10">
      <div className="mx-auto max-w-7xl px-5 flex flex-wrap items-center justify-between gap-x-6">
        <Link href="/" className="py-3 flex items-center gap-3">
          <span aria-hidden className="inline-block h-3 w-3 rotate-45 bg-gold" />
          <span className="font-serif text-lg leading-tight">Dubai Real Estate <span className="text-gold">Market Intelligence</span></span>
        </Link>
        <nav aria-label="Main" className="flex gap-1 overflow-x-auto -mx-2">
          {PAGES.map(([href, label]) => {
            const active = path === href || (href !== "/" && path.startsWith(href.slice(0, -1)));
            return (
              <Link key={href} href={href} aria-current={active ? "page" : undefined}
                className={`whitespace-nowrap px-2.5 py-4 text-sm border-b-2 transition-colors ${active ? "border-gold text-white" : "border-transparent text-mist hover:text-white"}`}>
                {label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
