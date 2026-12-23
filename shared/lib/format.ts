export const DASH = "–";

export function num(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined) return DASH;
  return value.toLocaleString("en-GB", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

export function aed(value: number | null | undefined): string {
  if (value === null || value === undefined) return DASH;
  if (value >= 1e9) return `AED ${num(value / 1e9, 1)}bn`;
  if (value >= 1e6) return `AED ${num(value / 1e6, 2)}m`;
  return `AED ${num(value)}`;
}

export function pct(value: number | null | undefined, digits = 1, signed = false): string {
  if (value === null || value === undefined) return DASH;
  return `${signed && value > 0 ? "+" : ""}${num(value, digits)}%`;
}

export function change(now: number, before: number): number {
  return (now / before - 1) * 100;
}

export function monthName(month: string): string {
  const [year, m] = month.split("-").map(Number);
  return new Date(Date.UTC(year, m - 1, 1)).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
}

/** "Community (DLD area)" -> "Community". */
export function shortName(label: string): string {
  return label.split(" (")[0];
}
