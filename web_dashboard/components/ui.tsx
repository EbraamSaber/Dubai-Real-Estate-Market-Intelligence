"use client";

import { useState, type ReactNode } from "react";
import { useData, type Load, type Photo } from "@/lib/data";
import { DASH } from "@/lib/format";

/** Photograph banner with the page title and the question the page answers. */
export function Hero({ photo: id, kicker, title, question, tall }: { photo: string; kicker: string; title: string; question: string; tall?: boolean }) {
  const photos = useData<Photo[]>("images.json");
  const photo = photos.data?.find((p) => p.id === id);
  return (
    <header className={`hero mb-6 ${tall ? "tall" : ""}`}>
      {photo && <img src={`/images/${photo.file}`} alt={photo.subject} />}
      <div>
        <div className="lux-kicker" style={{ color: "var(--gold)" }}>{kicker}</div>
        <h1>{title}</h1>
        <p>{question}</p>
      </div>
      {photo && <span className="hero-credit">{photo.subject} · {photo.artist}, {photo.licence}</span>}
    </header>
  );
}

/** Shows loading and error states until every dataset has arrived. */
export function Ready({ loads, children }: { loads: Load<unknown>[]; children: () => ReactNode }) {
  const error = loads.find((l) => l.error)?.error;
  if (error) return <div className="lux-card text-sm" role="alert">Data could not be loaded ({error}). Run the pipeline, then reload.</div>;
  if (loads.some((l) => l.data === undefined)) return <div className="lux-card text-sm text-muted" aria-busy="true">Loading data…</div>;
  return <div className="fade-in">{children()}</div>;
}

export function Empty({ children = "No records match these filters, or the sample is too small to show." }: { children?: ReactNode }) {
  return <p className="text-sm text-muted py-8 text-center">{children}</p>;
}

export interface Column { key: string; label: string; numeric?: boolean }
export type Row = Record<string, ReactNode>;

export function Table({ columns, rows, onRow }: { columns: Column[]; rows: Row[]; onRow?: (index: number) => void }) {
  if (!rows.length) return <Empty />;
  return (
    <div className="overflow-x-auto max-h-[28rem] overflow-y-auto">
      <table className="data">
        <thead><tr>{columns.map((c) => <th key={c.key} className={c.numeric ? "num" : ""}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className={onRow ? "cursor-pointer" : ""} onClick={onRow && (() => onRow(i))}
              tabIndex={onRow ? 0 : undefined} onKeyDown={onRow && ((e) => e.key === "Enter" && onRow(i))}>
              {columns.map((c) => <td key={c.key} className={c.numeric ? "num" : ""}>{row[c.key] ?? DASH}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** A titled panel. When `table` is given, the reader can switch from the chart to its numbers. */
export function Panel({ title, note, table, actions, children }: {
  title: string; note?: string; table?: { columns: Column[]; rows: Row[] }; actions?: ReactNode; children: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <section className="lux-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="lux-title">{title}</h2>
          {note && <p className="lux-note">{note}</p>}
        </div>
        <div className="flex gap-2">
          {actions}
          {table && <button className="btn btn-ghost" onClick={() => setAsTable(!asTable)} aria-pressed={asTable}>{asTable ? "Show chart" : "Show table"}</button>}
        </div>
      </div>
      <div className="mt-3">{asTable && table ? <Table {...table} /> : children}</div>
    </section>
  );
}

export function Select({ label, value, onChange, options }: {
  label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[];
}) {
  return (
    <label className="field">
      {label}
      <select className="control" value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  );
}

export function Segmented<T extends string>({ label, value, onChange, options }: {
  label: string; value: T; onChange: (v: T) => void; options: { value: T; label: string }[];
}) {
  return (
    <div className="field" role="group" aria-label={label}>
      {label}
      <span className="seg">
        {options.map((o) => <button key={o.value} type="button" className="btn btn-ghost" aria-pressed={value === o.value} onClick={() => onChange(o.value)}>{o.label}</button>)}
      </span>
    </div>
  );
}

export const HOME_OPTIONS: { value: "Apartment" | "Villa"; label: string }[] = [{ value: "Apartment", label: "Apartments" }, { value: "Villa", label: "Villas" }];
export const PERIOD_OPTIONS = [{ value: "3", label: "3 years" }, { value: "5", label: "5 years" }, { value: "all", label: "All" }];

/** First month (yyyy-mm) shown for a period choice, counted back from the reporting month. */
export function since(period: string, asOf: string): string {
  if (period === "all") return "0000-00";
  const [year, month] = asOf.split("-").map(Number);
  const start = new Date(Date.UTC(year - Number(period), month, 1));
  return start.toISOString().slice(0, 7);
}
