"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  ["/", "Overview"], ["/explorer/", "Market Explorer"], ["/sales/", "Sales Intelligence"],
  ["/rentals/", "Rental Intelligence"], ["/investment/", "Investment Opportunities"],
  ["/compare/", "Community Comparison"], ["/forecast/", "Forecast & Risk"],
  ["/methodology/", "Methodology & Data Sources"],
];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="bg-navy text-white">
      <div className="mx-auto max-w-7xl px-5 pt-4 pb-2 flex flex-wrap items-baseline justify-between gap-2">
        <Link href="/" className="text-lg font-semibold">Dubai Real Estate Market Intelligence</Link>
        <span className="text-xs text-white/70">Developed by Ebraam Saber</span>
      </div>
      <nav aria-label="Main" className="mx-auto max-w-7xl px-3 flex gap-1 overflow-x-auto">
        {PAGES.map(([href, label]) => {
          const active = path === href || (href !== "/" && path.startsWith(href.slice(0, -1)));
          return (
            <Link key={href} href={href} aria-current={active ? "page" : undefined}
              className={`whitespace-nowrap px-3 py-2 text-sm border-b-2 ${active ? "border-sand text-white" : "border-transparent text-white/70 hover:text-white"}`}>
              {label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
