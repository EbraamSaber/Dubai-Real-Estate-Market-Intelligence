"use client";

import { useState, type ReactNode } from "react";
import type { Load } from "@/lib/data";
import { DASH } from "@/lib/format";

export function PageTitle({ title, question }: { title: string; question: string }) {
  return (
    <header className="mb-6">
      <h1 className="text-2xl font-semibold text-navy">{title}</h1>
      <p className="text-muted mt-1 max-w-3xl">{question}</p>
    </header>
  );
}

/** Shows loading and error states until every dataset has arrived. */
export function Ready({ loads, children }: { loads: Load<unknown>[]; children: () => ReactNode }) {
  const error = loads.find((l) => l.error)?.error;
  if (error) return <div className="card text-sm" role="alert">Data could not be loaded ({error}). Run the pipeline, then reload.</div>;
  if (loads.some((l) => l.data === undefined)) return <div className="card text-sm text-muted" aria-busy="true">Loading data…</div>;
  return <>{children()}</>;
}

export function Empty({ children = "No records match these filters, or the sample is too small to show." }: { children?: ReactNode }) {
  return <p className="text-sm text-muted py-8 text-center">{children}</p>;
}

export function Kpi({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="card">
      <div className="text-xs font-medium text-muted uppercase tracking-wide">{label}</div>
      <div className="text-2xl font-semibold text-navy mt-1">{value}</div>
      {note && <div className="text-xs text-muted mt-1">{note}</div>}
    </div>
  );
}

export interface Column { key: string; label: string; numeric?: boolean }
export type Row = Record<string, ReactNode>;

export function Table({ columns, rows }: { columns: Column[]; rows: Row[] }) {
  if (!rows.length) return <Empty />;
  return (
    <div className="overflow-x-auto max-h-[28rem] overflow-y-auto">
      <table className="data">
        <thead><tr>{columns.map((c) => <th key={c.key} className={c.numeric ? "num" : ""}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>{columns.map((c) => <td key={c.key} className={c.numeric ? "num" : ""}>{row[c.key] ?? DASH}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** A titled panel. When `table` is given, the reader can switch from the chart to its numbers. */
export function Panel({ title, note, table, children }: {
  title: string; note?: string; table?: { columns: Column[]; rows: Row[] }; children: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <section className="card">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-semibold text-navy">{title}</h2>
          {note && <p className="text-xs text-muted mt-0.5">{note}</p>}
        </div>
        {table && (
          <button className="control shrink-0 text-xs" onClick={() => setAsTable(!asTable)} aria-pressed={asTable}>
            {asTable ? "Show chart" : "Show table"}
          </button>
        )}
      </div>
      <div className="mt-3">{asTable && table ? <Table {...table} /> : children}</div>
    </section>
  );
}

export function Select({ label, value, onChange, options }: {
  label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[];
}) {
  return (
    <label className="text-xs text-muted flex flex-col gap-1">
      {label}
      <select className="control text-ink max-w-xs" value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  );
}

export const HOME_OPTIONS = [{ value: "Apartment", label: "Apartments" }, { value: "Villa", label: "Villas" }];
