"use client";

import { useEffect, useState } from "react";

export type HomeType = "Apartment" | "Villa";

export interface Area {
  area_key: string; home_type: HomeType; label: string; area_name: string; community: string | null;
  sales: number; value_aed: number | null; median_price: number | null; median_psf: number | null;
  offplan_share: number | null; contracts: number; median_rent: number | null;
  gross_yield_pct: number | null; yield_segments: number | null; price_growth_pct: number | null;
  rent_growth_pct: number | null; volatility_pct: number | null; score: number | null; rank: number | null;
  rank_p05: number | null; rank_p95: number | null; rank_6m_earlier: number | null;
  part_price_growth: number | null; part_yield: number | null; part_rent_growth: number | null;
  part_activity: number | null; part_stability: number | null; cluster_name: string | null;
}

export interface SeriesPoint {
  area_key: string; home_type: HomeType; month: string; sales: number | null; psf: number | null;
  price: number | null; contracts: number | null; rent: number | null;
}

export interface MarketSales {
  month: string; home_type: string; sales: number; value_aed: number; median_price: number;
  median_psf: number; offplan_share: number;
}
export interface MarketRent {
  month: string; home_type: string; contracts: number; median_rent: number;
  median_rent_new: number; median_rent_renewed: number;
}
export interface Market { sales: MarketSales[]; rents: MarketRent[] }

export interface Period {
  sales: number; value: number; medianPrice: number; medianPsf: number; offplan: number;
  contracts: number; medianRent: number;
}
export type Headline = Record<"All" | HomeType, { now: Period; before: Period; yield: number }>;

export interface Meta {
  asOf: string; minSample: number; retrieved: string; sales: number; rents: number;
  salesTo: string; areas: number;
}

export interface Bedrooms {
  sales: { home_type: HomeType; bedrooms: number; reg_type: string; sales: number; median_price: number; median_psf: number }[];
  rents: { home_type: HomeType; bedrooms: number; contracts: number; median_rent: number; median_rent_new: number }[];
}

export interface Forecasts {
  selection: { metric: string; series: string; horizon: number; model: string; test_mae: number; test_rmse: number; test_mape: number; naive_test_mae: number; reliable: boolean }[];
  output: { metric: string; series: string; horizon: number; target: string; model: string; forecast: number; low_80: number; high_80: number; latest_actual: number }[];
  history: { metric: string; series: string; month: string; value: number | null }[];
  backtest: { metric: string; series: string; horizon: number; month: string; predicted: number }[];
}

export interface Insights {
  findings: { topic: string; finding: string }[];
  anomalies: { label: string; home_type: string; month: string; measure: string; gap_from_usual_pct: number }[];
  clusters: { cluster: number; cluster_name: string; areas: number; median_psf: number; gross_yield_pct: number; price_growth_pct: number; rent_growth_pct: number; volatility_pct: number }[];
  clusterSilhouette: number;
  sensitivity: { scenario: string; spearman: number; max_rank_move: number }[];
}

export type Load<T> = { data?: T; error?: string };

const cache = new Map<string, Promise<unknown>>();

function fetchJson(file: string): Promise<unknown> {
  if (!cache.has(file)) {
    const request = fetch(`/data/${file}`).then((r) => {
      if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
      return r.json();
    });
    request.catch(() => cache.delete(file)); // allow a retry after a failure
    cache.set(file, request);
  }
  return cache.get(file)!;
}

export function useData<T>(file: string): Load<T> {
  const [state, setState] = useState<Load<T>>({});
  useEffect(() => {
    let live = true;
    fetchJson(file)
      .then((data) => live && setState({ data: data as T }))
      .catch((error: Error) => live && setState({ error: error.message }));
    return () => { live = false; };
  }, [file]);
  return state;
}
