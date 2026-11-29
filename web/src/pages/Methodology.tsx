import { ArrowRight, BrainCircuit, CheckCircle2, Database, Download, Eraser, LineChart, Search, Sparkles, TriangleAlert } from "lucide-react";
import { ErrorState, Loading, PageHeader } from "../components/ui";
import { useData, type MetaData } from "../lib/data";
import { fmt } from "../lib/format";

const PIPELINE = [
  { icon: Download, title: "Ingest", text: "Download OPSD hourly time series; verify SHA-256 against the published checksum." },
  { icon: Eraser, title: "Clean", text: "Keep 7 Germany columns, remove 2 impossible night-solar values, fill only gaps ≤ 3 h, flag every change." },
  { icon: Database, title: "Model in SQL", text: "SQL Server star schema (fact, date dimension, metadata), analytical views, 22 reconciliation checks." },
  { icon: Search, title: "Analyse", text: "Distributions, seasonality, paired weekend test, rank correlations, autocorrelation, yearly KPIs." },
  { icon: LineChart, title: "Forecast", text: "Chronological back-test of baselines, ridge and gradient boosting vs the official forecast." },
  { icon: TriangleAlert, title: "Detect anomalies", text: "Leave-one-year-out expected load, robust z-scores, IsolationForest, data-quality rules." },
  { icon: Sparkles, title: "Serve", text: "Static React site from pre-computed JSON; FastAPI + Claude analyst over read-only tools." },
];

const STACK: [string, string[]][] = [
  ["Data & analysis", ["Python 3.12", "pandas", "NumPy", "SciPy", "statsmodels", "Jupyter"]],
  ["Database", ["SQL Server (LocalDB)", "T-SQL views & window functions", "pyodbc"]],
  ["Machine learning", ["scikit-learn (gradient boosting, ridge, IsolationForest)"]],
  ["AI", ["Claude API (Anthropic)", "tool use with strict schemas"]],
  ["Backend", ["FastAPI", "Uvicorn", "Pydantic"]],
  ["Frontend", ["React 18", "TypeScript", "Vite", "Tailwind CSS", "Recharts"]],
  ["Engineering", ["Git / GitHub", "automated tests"]],
];

const CHECKS = [
  ["Raw file integrity", "SHA-256 matches the published checksum"],
  ["Cleaning", "Only flagged cells differ from the raw data; annual means unchanged"],
  ["Database", "22 / 22 reconciliation checks: counts, sums, extremes, daily & monthly views vs pandas and raw CSV"],
  ["Forecast leakage", "Features identical when all data after day D-2 is hidden (6 / 6 days, incl. DST and holidays)"],
  ["Forecast fairness", "All models scored on identical hours; settings chosen on 2018 only; 2019 untouched"],
  ["Anomaly sensitivity", "Injection test: 72% of 12% deviations caught, 0.7% of hours flagged"],
  ["AI analyst", "Every data tool cross-checked against the SQL database; tool loop covered by automated tests"],
  ["Software", "44 automated tests across the AI analyst, API and dashboard, plus a JSON-export check and a strict TypeScript production build"],
];

const SQL = `-- Month-over-month and year-over-year change (LAG)
SELECT [year], [month], avg_load_mw,
  100.0 * (avg_load_mw
    / LAG(avg_load_mw, 1)  OVER (ORDER BY [year], [month]) - 1) AS mom_pct,
  100.0 * (avg_load_mw
    / LAG(avg_load_mw, 12) OVER (ORDER BY [year], [month]) - 1) AS yoy_pct
FROM dbo.vw_monthly_energy        -- complete local days only
ORDER BY [year], [month];

-- Weekday vs weekend demand per year
SELECT [year],
  AVG(CASE WHEN is_weekend = 0 THEN avg_load_mw END) AS weekday_mw,
  AVG(CASE WHEN is_weekend = 1 THEN avg_load_mw END) AS weekend_mw
FROM dbo.vw_daily_energy
WHERE is_complete_day = 1
GROUP BY [year];`;

export default function Methodology() {
  const { data: meta, error } = useData<MetaData>("meta");
  if (error) return <ErrorState message={error} />;
  if (!meta) return <Loading />;
  return (
    <>
      <PageHeader title="From raw grid data to decisions">
        An end-to-end analytics project: every step is reproducible from scripts, validated against an independent
        source, and documented — including what the data cannot tell us.
      </PageHeader>

      <section className="card p-5">
        <h2 className="mb-4 text-[19px] font-normal tracking-tight">Pipeline</h2>
        <ol className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
          {PIPELINE.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="relative rounded-lg border border-line bg-sunken p-3.5">
              <div className="mb-2 flex items-center justify-between">
                <div className="grid h-8 w-8 place-items-center rounded-lg bg-brandsoft text-brand"><Icon size={16} /></div>
                <span className="tnum text-xs text-muted">{String(i + 1).padStart(2, "0")}</span>
              </div>
              <div className="text-sm font-semibold">{title}</div>
              <p className="mt-1 text-xs leading-relaxed text-ink2">{text}</p>
              {i < PIPELINE.length - 1 && <ArrowRight size={14} className="absolute -right-2.5 top-1/2 hidden -translate-y-1/2 text-muted xl:block" />}
            </li>
          ))}
        </ol>
      </section>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-2">
        <section className="card p-5">
          <h2 className="mb-1 text-[19px] font-normal tracking-tight">How results were validated</h2>
          
          <ul className="space-y-2.5">
            {CHECKS.map(([t, d]) => (
              <li key={t} className="flex gap-2.5 text-[13px]"><CheckCircle2 size={16} className="mt-0.5 shrink-0" style={{ color: "var(--c3)" }} />
                <span><b className="font-medium">{t}.</b> <span className="text-ink2">{d}</span></span></li>
            ))}
          </ul>
        </section>

        <section className="card flex flex-col p-5">
          <h2 className="mb-1 text-[19px] font-normal tracking-tight">SQL behind the dashboard</h2>
          <p className="mb-3 text-[13px] text-muted">Window functions and conditional aggregation over analytical views (T-SQL).</p>
          <pre className="flex-1 overflow-x-auto rounded-lg border border-line bg-sunken p-4 text-[11.5px] leading-relaxed text-ink"><code>{SQL}</code></pre>
        </section>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-3">
        <section className="card p-5 xl:col-span-2">
          <h2 className="mb-4 flex items-center gap-2 text-[19px] font-normal tracking-tight"><BrainCircuit size={17} className="text-brand" />Tech stack</h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {STACK.map(([k, items]) => (
              <div key={k}><div className="label mb-1.5">{k}</div>
                <div className="flex flex-wrap gap-1.5">{items.map((i) => <span key={i} className="chip">{i}</span>)}</div></div>
            ))}
          </div>
        </section>
        <section className="card p-5">
          <h2 className="mb-3 text-[19px] font-normal tracking-tight">Dataset</h2>
          <dl className="space-y-2.5 text-[13px]">
            <div><dt className="text-muted">Scope</dt><dd>{meta.scope}</dd></div>
            <div><dt className="text-muted">Coverage (UTC)</dt><dd className="tnum">{meta.coverage_utc[0].slice(0, 16)} → {meta.coverage_utc[1].slice(0, 16)}</dd></div>
            <div><dt className="text-muted">Hourly records</dt><dd className="tnum">{fmt(meta.rows.hourly, 0)}</dd></div>
          </dl>
        </section>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-2">
        <section className="card p-5">
          <h2 className="mb-3 text-[19px] font-normal tracking-tight">Sources and credits</h2>
          <ul className="space-y-2.5 text-[13px] leading-relaxed text-ink2">
            <li><b className="text-ink">Original source:</b> ENTSO-E Transparency Platform. Values shown are re-used, cleaned and aggregated versions of data published there.</li>
            <li><b className="text-ink">Data package:</b> Open Power System Data. 2020. Data Package Time series. Version 2020-10-06.{" "}
              <a className="text-brand underline-offset-2 hover:underline" href="https://doi.org/10.25832/time_series/2020-10-06" target="_blank" rel="noreferrer">https://doi.org/10.25832/time_series/2020-10-06</a>. (Primary data from various sources, for a complete list see URL).</li>
            <li>Independent, non-commercial portfolio project — <b className="text-ink">not affiliated with, sponsored or endorsed by ENTSO-E, its members or OPSD</b>. Copyright in primary data may belong to the transmission system operators.</li>
          </ul>
        </section>
        <section className="card p-5">
          <h2 className="mb-3 text-[19px] font-normal tracking-tight">Limitations</h2>
          <ul className="list-disc space-y-1.5 pl-5 text-[13px] leading-relaxed text-ink2">
            <li>Historical data (2015 – Sep 2020) for Germany as a whole; not live.</li>
            <li>"Wind + solar vs demand" is not the full renewable share (no hydro, biomass).</li>
            <li>Day-ahead prices exist only from 30 Sep 2018.</li>
            <li>No weather data; regional and school holidays are not modelled.</li>
            <li>Forecasts are back-tests; relationships shown are associations, not proven causes.</li>
          </ul>
        </section>
      </div>
    </>
  );
}
