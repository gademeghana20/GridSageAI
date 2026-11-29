import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, ComposedChart, Line, ReferenceArea, ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis } from "recharts";
import clsx from "clsx";
import { ChartCard, ChartTooltip, DataTable, ErrorState, Kpi, LegendItems, Loading, PageHeader } from "../components/ui";
import { useData, type AnomaliesData, type AnomalyEvent } from "../lib/data";
import { fmt, localDateTime, localDayShort, localHM, localYearMonth, niceAxis, utcAt } from "../lib/format";
import { useChartColors } from "../lib/theme";

const METHODS: Record<string, string> = {
  demand_residual: "Hourly vs expected", daily_residual: "Whole day vs expected",
  daily_shape: "Unusual daily shape", data_quality: "Data quality",
};
const TYPE_LABEL: Record<string, string> = {
  above_expected: "Above expected", below_expected: "Below expected", unusual_shape: "Unusual shape",
  stuck_value: "Stuck value", unusual_ramp: "Implausible jump",
};

export default function Anomalies() {
  const { data, error } = useData<AnomaliesData>("anomalies");
  const c = useChartColors();
  const [methods, setMethods] = useState<string[]>(Object.keys(METHODS));
  const [ctx, setCtx] = useState<"all" | "known" | "unknown">("all");
  const [year, setYear] = useState<"all" | number>("all");
  const [selected, setSelected] = useState<number | null>(null);

  const yearOf = (e: AnomalyEvent) => localYearMonth(utcAt(data!.startUtc, e.start)).year;
  const events = useMemo(() => {
    if (!data) return [];
    return data.events.filter((e) => methods.includes(e.method) && (ctx === "all" || (ctx === "known") === (e.context !== ""))
      && (year === "all" || yearOf(e) === year)).sort((a, b) => a.start - b.start);
  }, [data, methods, ctx, year]); // yearOf only reads data

  const quarters = useMemo(() => {
    if (!data) return [];
    const q: Record<string, { q: string; known: number; unknown: number }> = {};
    for (let y = 2015; y <= 2020; y++) for (let k = 1; k <= 4; k++) if (!(y === 2020 && k === 4)) q[`${y} Q${k}`] = { q: `${y} Q${k}`, known: 0, unknown: 0 };
    events.forEach((e) => {
      const { year: y, month: m } = localYearMonth(utcAt(data.startUtc, e.start));
      const key = `${y} Q${Math.floor((m - 1) / 3) + 1}`;
      if (q[key]) q[key][e.context ? "known" : "unknown"] += 1;
    });
    return Object.values(q);
  }, [data, events]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <Loading />;
  const strongest = [...events].filter((e) => e.method === "demand_residual").sort((a, b) => (b.z ?? 0) - (a.z ?? 0))[0] ?? events[0];
  const ev = events.find((e) => e.id === selected) ?? strongest;
  const demand = data.events.filter((e) => e.method === "demand_residual" || e.method === "daily_residual");
  const explained = demand.filter((e) => e.context).length / demand.length * 100;
  const toggleMethod = (m: string) => setMethods((s) => s.includes(m) ? (s.length > 1 ? s.filter((x) => x !== m) : s) : [...s, m]);

  return (
    <>
      <PageHeader eyebrow="Anomaly detection" title="Which hours and days were unusual?">
        A model estimates what demand should have been for every hour from the calendar and recent history. Hours far
        from that expectation are flagged and checked against known calendar events. Context is not proof of cause.
      </PageHeader>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Kpi label="Hours flagged" value={fmt(data.flagged.length, 0)} note={`${fmt(data.flagged.length / data.scoredHours * 100, 2)}% of ${fmt(data.scoredHours, 0)} scored hours`} />
        <Kpi label="Events detected" value={fmt(data.events.length, 0)} note="Across 4 detection methods" />
        <Kpi label="Demand events with known context" value={fmt(explained, 0)} unit="%" note="Most often regional holidays (e.g. Corpus Christi)" />
      </div>

      <div className="card mt-5 flex flex-wrap items-center gap-2 p-3 sm:p-4">
        <span className="label mr-1">Method</span>
        {Object.entries(METHODS).map(([k, label]) => (
          <button key={k} onClick={() => toggleMethod(k)} aria-pressed={methods.includes(k)}
            className={clsx("chip", methods.includes(k) ? "border-brand/60 text-ink" : "text-muted hover:text-ink")}>{label}</button>
        ))}
        <span className="mx-1 hidden h-5 w-px bg-line sm:block" />
        <select aria-label="Context" value={ctx} onChange={(e) => setCtx(e.target.value as typeof ctx)}
          className="rounded-lg border border-line bg-surface px-2.5 py-1 text-[13px] text-ink">
          <option value="all">All events</option><option value="known">With known context</option><option value="unknown">No explanation found</option>
        </select>
        <select aria-label="Year" value={year} onChange={(e) => setYear(e.target.value === "all" ? "all" : Number(e.target.value))}
          className="rounded-lg border border-line bg-surface px-2.5 py-1 text-[13px] text-ink">
          <option value="all">All years</option>{[2015, 2016, 2017, 2018, 2019, 2020].map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
        <span className="chip ml-auto tnum">{events.length} events</span>
      </div>

      <ChartCard className="mt-5" title="When anomalies happened" subtitle="Events per quarter, by whether a calendar explanation was found">
        <div className="mb-2"><LegendItems items={[{ label: "Known calendar context", color: c.c1 }, { label: "No explanation found", color: c.muted }]} /></div>
        <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={200}>
          <BarChart data={quarters} margin={{ top: 5, right: 8, left: -24, bottom: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="q" tickLine={false} interval={3} tickFormatter={(q: string) => q.slice(0, 4)} />
            <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
            <Tooltip cursor={{ fill: "var(--grid)", fillOpacity: 0.4 }} content={<ChartTooltip format={(v) => `${v} events`} />} />
            <Bar dataKey="known" name="Known context" stackId="a" fill={c.c1} isAnimationActive={false} maxBarSize={22} />
            <Bar dataKey="unknown" name="No explanation" stackId="a" fill={c.muted} radius={[3, 3, 0, 0]} isAnimationActive={false} maxBarSize={22} />
          </BarChart>
        </ResponsiveContainer></div>
      </ChartCard>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-5">
        <section className="card flex flex-col p-4 sm:p-5 xl:col-span-2">
          <h2 className="text-[16px] font-semibold tracking-tight">Event list</h2>
          <p className="mb-3 mt-0.5 text-[13px] text-muted">Select an event to see it on the chart.</p>
          <div className="max-h-[430px] overflow-auto rounded-lg border border-line">
            {events.length === 0 && <div className="p-4 text-sm text-muted">No events match the filters.</div>}
            {events.map((e) => (
              <button key={e.id} onClick={() => setSelected(e.id)}
                className={clsx("block w-full border-b border-line/70 px-3 py-2.5 text-left text-[13px] last:border-0 transition-colors",
                  ev?.id === e.id ? "bg-brandsoft" : "hover:bg-sunken")}>
                <div className="flex items-center justify-between gap-2">
                  <span className="tnum font-medium">{localDateTime(utcAt(data.startUtc, e.start))}</span>
                  <span className="tnum text-xs text-ink2">{e.pct !== null ? `${e.pct > 0 ? "+" : ""}${fmt(e.pct, 1)}%` : ""}</span>
                </div>
                <div className="mt-0.5 text-xs text-ink2">{METHODS[e.method]} · {TYPE_LABEL[e.type] ?? e.type} · {e.hours} h</div>
                {e.context && <div className="mt-1 text-xs text-brand">{e.context}</div>}
              </button>
            ))}
          </div>
        </section>

        <div className="xl:col-span-3">{ev && <EventDetail data={data} ev={ev} colors={c} />}</div>
      </div>

      <ChartCard className="mt-5" title="How sensitive is the detector?"
        subtitle="Share of synthetic spikes and dips caught"
        footnote="Changes of 12% or more are usually caught; changes below ~5% are not.">
        <SensitivityTable rows={data.injection} />
      </ChartCard>
    </>
  );
}

function EventDetail({ data, ev, colors: c }: { data: AnomaliesData; ev: AnomalyEvent; colors: ReturnType<typeof useChartColors> }) {
  const flaggedSet = useMemo(() => new Set(data.flagged), [data.flagged]);
  const rows = useMemo(() => {
    const a = Math.max(0, ev.start - 48), b = Math.min(data.actual.length - 1, ev.end + 48);
    return Array.from({ length: b - a + 1 }, (_, j) => {
      const i = a + j, act = data.actual[i], exp = data.expected[i];
      return { i, actual: act === null ? null : act / 1000, expected: exp === null ? null : exp / 1000,
        flag: flaggedSet.has(i) && act !== null ? act / 1000 : null };
    });
  }, [data, ev, flaggedSet]);
  const vals = rows.flatMap((r) => [r.actual, r.expected]).filter((v): v is number => v !== null);
  const ya = niceAxis(Math.min(...vals), Math.max(...vals), 5);
  return (
    <ChartCard title={`Event detail · ${localDateTime(utcAt(data.startUtc, ev.start))}`}
      subtitle={`${METHODS[ev.method]} · ${ev.detail}`}
      footnote={<>Known context: <b className="text-ink2">{ev.context || "none found"}</b></>}>
      <div className="mb-2"><LegendItems items={[{ label: "Actual", color: c.ink }, { label: "Expected (model)", color: c.c2, dashed: true }, { label: "Flagged hour", color: c.c1 }]} /></div>
      <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={360}>
        <ComposedChart data={rows} margin={{ top: 5, right: 8, left: -12, bottom: 0 }}>
          <CartesianGrid vertical={false} />
          <ReferenceArea x1={ev.start} x2={ev.end === ev.start ? ev.end + 0.9 : ev.end} fill="var(--grid)" fillOpacity={0.55} ifOverflow="extendDomain" />
          <XAxis dataKey="i" type="number" domain={["dataMin", "dataMax"]} tickFormatter={(i: number) => localDayShort(utcAt(data.startUtc, i))}
            ticks={rows.filter((r) => localHM(utcAt(data.startUtc, r.i)) === "00:00").map((r) => r.i)} tickLine={false} />
          <YAxis domain={ya.domain} ticks={ya.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false} axisLine={false} width={40} />
          <Tooltip content={<ChartTooltip labelFormat={(l) => localDateTime(utcAt(data.startUtc, Number(l)))} format={(v) => `${fmt(v, 1)} GW`} />} />
          <Line dataKey="expected" name="Expected" stroke={c.c2} strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
          <Line dataKey="actual" name="Actual" stroke={c.ink} strokeWidth={2} dot={false} isAnimationActive={false} />
          <Scatter dataKey="flag" name="Flagged" fill={c.c1} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer></div>
    </ChartCard>
  );
}

function SensitivityTable({ rows }: { rows: AnomaliesData["injection"] }) {
  const sizes = [...new Set(rows.map((r) => r.size))].sort((a, b) => a - b);
  const thr = [...new Set(rows.map((r) => r.threshold))].sort((a, b) => a - b);
  const cell = (s: number, t: number) => {
    const v = rows.filter((r) => r.size === s && r.threshold === t);
    return v.reduce((a, r) => a + r.recall, 0) / v.length * 100;
  };
  const flag = (t: number) => rows.find((r) => r.threshold === t)!.flagShare * 100;
  return (
    <div className="overflow-x-auto">
      <DataTable
        columns={[{ key: "s", label: "Injected change" }, ...thr.map((t) => ({ key: String(t), label: `z ≥ ${t}${t === 4 ? " (used)" : ""}`, align: "right" as const }))]}
        rows={[...sizes.map((s) => ({ s: `${s}% of load`, ...Object.fromEntries(thr.map((t) => [String(t),
          <span className={clsx(t === 4 && "font-semibold text-ink")}>{fmt(cell(s, t), 0)}%</span>])) })),
          { s: <span className="text-muted">Share of all hours flagged</span>, ...Object.fromEntries(thr.map((t) => [String(t), <span className="text-muted">{fmt(flag(t), 1)}%</span>])) }]} />
    </div>
  );
}
