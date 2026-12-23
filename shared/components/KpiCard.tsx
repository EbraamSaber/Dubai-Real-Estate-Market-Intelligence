"use client";

import { CountUp } from "./CountUp";

export function KpiCard({ label, value, format, note }: { label: string; value: number; format: (n: number) => string; note?: string }) {
  return (
    <div className="lux-card kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value"><CountUp value={value} format={format} /></div>
      {note && <div className="kpi-note">{note}</div>}
    </div>
  );
}
