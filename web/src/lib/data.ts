// Typed loaders for the pre-computed JSON in /public/data (built by src/app_data/export_web_json.py).
import { useEffect, useState } from "react";

export interface Kpi {
  year: number; avgLoadGw: number; peakLoadGw: number; totalTwh: number | null; loadFactor: number;
  windSolarPct: number; minResidualGw: number; negativePriceHours: number | null; entsoeMapePct: number; hours: number;
}
export interface OverviewData {
  headline: { oursMape2019: number; entsoeMape2019: number; flaggedHours: number; flaggedShare: number; events: number;
    demandEventsExplainedPct: number; hours: number; days: number; rhoLoad: number; rhoResidual: number };
  kpis: Kpi[];
  mix: { year: number; loadTwh: number; windTwh: number; solarTwh: number; hours: number }[];
  weekendEffect: { year: number; pct: number }[];
  daily: { date: string[]; avg: number[]; d7: (number | null)[]; d28: (number | null)[]; peak: number[]; wind: number[]; solar: number[] };
}
export interface PatternsData {
  years: number[];
  profile: [number, number, number, number, number][]; // year, weekend(0/1), hour, sumMW, n
  weekday: [number, number, number, number][];          // year, dow, sum of daily avg MW, n days
  heatmap: [number, number, number, number, number][];  // year, month, hour, sumMW, n
  price: { period: [string, string]; hours: number; rhoLoad: number; rhoResidual: number; sample: [number, number, number][] };
}
export type ModelKey = "gradient_boosting" | "entsoe_day_ahead" | "hybrid_entsoe_plus_gb" | "seasonal_naive_168h" | "ridge";
export interface FoldSeries {
  startUtc: string; actual: (number | null)[];
  gradient_boosting: (number | null)[]; entsoe_day_ahead: (number | null)[]; hybrid_entsoe_plus_gb: (number | null)[];
  seasonal_naive_168h: (number | null)[]; ridge: (number | null)[];
  monthly: { month: string; ours: number; entsoe: number }[];
}
export interface Metric {
  fold: string; model: string; hours: number; mape: number; mae: number; rmse: number; bias: number; mapeHolidays: number; mapeNormal: number;
}
export interface ForecastingData { metrics: Metric[]; folds: Record<"test_2019" | "test_2020", FoldSeries> }
export interface AnomalyEvent {
  id: number; method: string; series: string; type: string; start: number; end: number; hours: number;
  pct: number | null; z: number | null; detail: string; context: string;
}
export interface AnomaliesData {
  startUtc: string; actual: (number | null)[]; expected: (number | null)[]; flagged: number[]; scoredHours: number;
  events: AnomalyEvent[];
  injection: { threshold: number; size: number; direction: string; recall: number; flagShare: number }[];
}
export interface MetaData {
  source: string; source_url: string; scope: string; coverage_utc: [string, string]; license_status: string;
  built_at_utc: string; rows: Record<string, number>;
}

const cache = new Map<string, Promise<unknown>>();

export function loadJson<T>(name: string): Promise<T> {
  if (!cache.has(name)) {
    cache.set(name, fetch(`${import.meta.env.BASE_URL}data/${name}.json`).then((r) => {
      if (!r.ok) throw new Error(`Could not load ${name} (${r.status})`);
      return r.json();
    }));
  }
  return cache.get(name) as Promise<T>;
}

export function useData<T>(name: string): { data: T | null; error: string | null } {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    loadJson<T>(name).then((d) => alive && setData(d)).catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, [name]);
  return { data, error };
}

export const MODEL_NAMES: Record<string, string> = {
  gradient_boosting: "GridSage gradient boosting",
  hybrid_entsoe_plus_gb: "Hybrid: ENTSO-E + correction",
  entsoe_day_ahead: "ENTSO-E official forecast",
  ridge: "Linear (ridge)",
  seasonal_naive_168h: "Same hour last week",
  ma_same_hour_4w: "Avg same hour, last 4 weeks",
  naive_48h: "Same hour 2 days ago",
};

export const API_URL: string | undefined = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") || undefined;
