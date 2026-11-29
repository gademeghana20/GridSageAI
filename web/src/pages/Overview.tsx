import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Area, CartesianGrid, ComposedChart, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Activity, ArrowRight, BarChart3, Bot, CalendarRange, Gauge, ShieldCheck, TriangleAlert, Wind } from "lucide-react";
import { BarList, ChartCard, ChartTooltip, DataTable, Donut, ErrorState, Kpi, LegendItems, Loading, SectionTitle, Segmented } from "../components/ui";
import { useData, type OverviewData } from "../lib/data";
import { fmt, isoDateLabel, niceAxis, pct } from "../lib/format";
import { useChartColors } from "../lib/theme";

export default function Overview() {
  const { data, error } = useData<OverviewData>("overview");
  const c = useChartColors();
  const [range, setRange] = useState<"all" | number>("all");

  const daily = useMemo(() => {
    if (!data) return [];
    const d = data.daily;
    return d.date.map((date, i) => ({ date, avg: d.avg[i], d7: d.d7[i], d28: d.d28[i], peak: d.peak[i] }))
      .filter((r) => range === "all" || r.date.startsWith(String(range)));
  }, [data, range]);
  const xTicks = useMemo(() => {
    const seen = new Set<string>(), out: string[] = [];
    daily.forEach((r) => { const key = range === "all" ? r.date.slice(0, 4) : r.date.slice(0, 7); if (!seen.has(key)) { seen.add(key); out.push(r.date); } });
    return out;
  }, [daily, range]);
  const yAxis = useMemo(() => {
    const v = daily.flatMap((r) => [r.avg, r.d7 ?? r.avg]);
    return v.length ? niceAxis(Math.min(...v), Math.max(...v), 5) : { domain: [0, 1] as [number, number], ticks: [0, 1] };
  }, [daily]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <Loading />;
  const k = Object.fromEntries(data.kpis.map((x) => [x.year, x]));
  const [y19, y18] = [k[2019], k[2018]];
  const h = data.headline;
  const first = data.kpis[0];
  const mix19 = data.mix.find((m) => m.year === 2019)!;

  return (
    <>
      <Hero hours={h.hours} />

      <SectionTitle>2019 at a glance</SectionTitle>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi big label="Electricity used" value={fmt(y19.totalTwh, 0)} unit="TWh" note={<>{pct((y19.totalTwh! / y18.totalTwh! - 1) * 100, 1, true)} vs 2018</>} />
        <Kpi big label="Peak hourly demand" value={fmt(y19.peakLoadGw, 1)} unit="GW"
          note={<>All-time high in data: {fmt(Math.max(...data.kpis.map((x) => x.peakLoadGw)), 1)} GW (2017)</>} />
        <Kpi big label="Wind + solar vs demand" value={fmt(y19.windSolarPct, 1)} unit="%"
          help="Wind + solar generation divided by load. Not the full renewable share (hydro, biomass excluded)."
          note={<>Up from {fmt(first.windSolarPct, 0)}% in 2015</>} />
        <Kpi big label="Day-ahead forecast error" value={fmt(h.oursMape2019, 2)} unit="% MAPE"
          help="Mean absolute percentage error on the unseen 2019 test year. Lower is better."
          note={<>Official ENTSO-E forecast: {fmt(h.entsoeMape2019, 2)}%</>} />
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ChartCard title="How 2019 demand was met" subtitle="Energy over the year, TWh"
          footnote="“Rest” is covered by all other generation (fossil, nuclear, hydro, biomass) and net imports."
          table={<DataTable columns={[{ key: "s", label: "Source" }, { key: "v", label: "TWh", align: "right" }, { key: "p", label: "Share", align: "right" }]}
            rows={([["Wind", mix19.windTwh], ["Solar", mix19.solarTwh], ["Rest of demand", mix19.loadTwh - mix19.windTwh - mix19.solarTwh]] as [string, number][])
              .map(([s, v]) => ({ s, v: fmt(v, 1), p: pct(v / mix19.loadTwh * 100, 1) }))} />}>
          <Donut centerLabel="TWh demand" pctDigits={1} format={(v) => fmt(v, 0)} items={[
            { label: "Wind", value: mix19.windTwh, color: c.c1 },
            { label: "Solar", value: mix19.solarTwh, color: c.c2 },
            { label: "Rest of demand", value: mix19.loadTwh - mix19.windTwh - mix19.solarTwh, color: c.muted, note: "other generation and net imports" },
          ]} />
        </ChartCard>
        <ChartCard title="The weekend effect" subtitle="How much lower weekend demand is than on weekdays"
          footnote="Weekends were lower in 99% of 299 complete weeks."
          table={<DataTable columns={[{ key: "y", label: "Year" }, { key: "v", label: "Weekend vs weekday", align: "right" }]}
            rows={data.weekendEffect.map((x) => ({ y: x.year, v: pct(x.pct, 1) }))} />}>
          <BarList color={c.c1} format={(v) => `${fmt(v, 1)}% lower`}
            items={data.weekendEffect.map((x) => ({ label: x.year === 2020 ? "2020 (Jan–Sep)" : String(x.year), value: -x.pct }))} />
        </ChartCard>
      </div>

      <SectionTitle actions={<Segmented ariaLabel="Year" value={range} onChange={setRange}
        options={[{ value: "all", label: "All years" }, ...data.kpis.map((x) => ({ value: x.year, label: String(x.year) }))]} />}>
        Demand over time
      </SectionTitle>
      <ChartCard title="Daily electricity demand" subtitle="Average load per day, GW"
        footnote="Spring 2020 dips during COVID-19 restrictions; the data alone cannot prove the cause."
        table={<DataTable columns={[{ key: "date", label: "Date" }, { key: "avg", label: "Avg GW", align: "right" }, { key: "peak", label: "Peak GW", align: "right" }]}
          rows={daily.slice(-400).reverse().map((r) => ({ date: r.date, avg: fmt(r.avg, 1), peak: fmt(r.peak, 1) }))} />}>
        <div className="mb-2"><LegendItems items={[{ label: "7-day average", color: c.c2 }, { label: "28-day average", color: c.c1 }]} /></div>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={daily} margin={{ top: 5, right: 8, left: -12, bottom: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="date" ticks={xTicks} interval={0} tickFormatter={(d: string) => range === "all" ? d.slice(0, 4) : isoDateLabel(d).slice(3, 6)} tickLine={false} />
            <YAxis domain={yAxis.domain} ticks={yAxis.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false} axisLine={false} unit=" GW" width={62} />
            <Tooltip content={<ChartTooltip labelFormat={(l) => isoDateLabel(String(l))} format={(v) => `${fmt(v, 1)} GW`} />} />
            <Area dataKey="d7" name="7-day average" stroke={c.c2} strokeWidth={1.3} fill={c.c2} fillOpacity={0.08} dot={false} isAnimationActive={false} connectNulls />
            <Line dataKey="d28" name="28-day average" stroke={c.c1} strokeWidth={2.4} dot={false} isAnimationActive={false} connectNulls />
            <Line dataKey="avg" name="Daily average" stroke="transparent" dot={false} activeDot={{ r: 4, fill: c.c1, stroke: "var(--tooltip-bg)", strokeWidth: 2 }} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </ChartCard>

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-5">
        <ChartCard className="lg:col-span-2" title="Wind + solar relative to demand" subtitle="Share of load, % · 2020 = January–September"
          table={<DataTable columns={[{ key: "y", label: "Year" }, { key: "v", label: "% of load", align: "right" }]}
            rows={data.kpis.map((x) => ({ y: x.year, v: fmt(x.windSolarPct, 1) }))} />}>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={data.kpis} margin={{ top: 24, right: 16, left: -18, bottom: 0 }}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="year" tickLine={false} tickFormatter={(y: number) => (y === 2020 ? "2020*" : String(y))} />
              <YAxis domain={[0, 50]} ticks={[0, 10, 20, 30, 40, 50]} tickLine={false} axisLine={false} unit="%" />
              <Tooltip content={<ChartTooltip format={(v) => `${fmt(v, 1)}%`} />} />
              <Line dataKey="windSolarPct" name="Wind + solar" stroke={c.c1} strokeWidth={2.4} isAnimationActive={false}
                dot={{ r: 5, fill: c.c1, stroke: "var(--tooltip-bg)", strokeWidth: 2 }}>
                <LabelList dataKey="windSolarPct" position="top" offset={11} formatter={(v: number) => `${fmt(v, 0)}%`} style={{ fill: c.axis, fontSize: 12 }} />
              </Line>
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <section className="card p-5 lg:col-span-3">
          <h3 className="mb-4 text-[19px] font-normal tracking-tight">Key findings</h3>
          <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <Finding icon={CalendarRange} to="/patterns" title="Three demand cycles"
              text="Daily (peak ~11:00), weekly (weekends ~18% lower) and yearly (February highest, May lowest)." />
            <Finding icon={Wind} to="/patterns" title="Prices follow residual load"
              text={`Rank correlation ${fmt(h.rhoResidual, 2)} with load minus wind and solar, vs ${fmt(h.rhoLoad, 2)} with total load.`} />
            <Finding icon={Gauge} to="/forecasting" title="Beats the 2019 benchmark"
              text={`${fmt(h.oursMape2019, 2)}% vs ${fmt(h.entsoeMape2019, 2)}% error — largely because the official forecast ran ~1.3 GW low.`} />
            <Finding icon={TriangleAlert} to="/anomalies" title={`${h.flaggedHours} unusual hours`}
              text={`${fmt(h.flaggedShare, 2)}% of hours; ${h.demandEventsExplainedPct}% of demand events match a calendar event.`} />
          </ul>
        </section>
      </div>
    </>
  );
}

function Hero({ hours }: { hours: number }) {
  const features = [
    { icon: BarChart3, t: "Patterns in seconds", d: "Daily, weekly and seasonal demand cycles at a glance." },
    { icon: Activity, t: "Day-ahead forecasts", d: "Back-tested against the official ENTSO-E forecast." },
    { icon: TriangleAlert, t: "Anomalies explained", d: "Unusual hours matched to holidays and calendar events." },
    { icon: ShieldCheck, t: "Every number verified", d: "Reconciled against SQL and the raw source data." },
  ];
  return (
    <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#cb181d] via-[#a50f15] to-[#67000d] p-6 text-white sm:p-9">
      <div className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full bg-white/10" />
      <div className="pointer-events-none absolute -bottom-32 left-1/3 h-72 w-72 rounded-full bg-white/[0.06]" />
      <div className="relative grid gap-8 lg:grid-cols-[1.15fr_1fr] lg:items-center">
        <div>
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-medium">Germany · {fmt(hours, 0)} hours of grid data</div>
          <h1 className="text-[32px] font-bold leading-[1.1] tracking-tight sm:text-[40px]">From raw grid data<br />to clear decisions.</h1>
          <p className="mt-3 max-w-xl text-[15px] leading-relaxed text-white/85">
            Demand patterns, day-ahead forecasts and anomaly detection for Germany's power grid.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/forecasting" className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-[#a50f15] hover:opacity-95">
              Explore forecasts <ArrowRight size={16} /></Link>
            <Link to="/analyst" className="inline-flex items-center gap-2 rounded-full border border-white/60 px-5 py-2.5 text-sm font-medium text-white hover:bg-white/10">
              <Bot size={16} /> Ask the AI analyst</Link>
          </div>
        </div>
        <ul className="space-y-4">
          {features.map(({ icon: Icon, t, d }) => (
            <li key={t} className="flex gap-3">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white/15"><Icon size={17} /></span>
              <span><span className="block text-[15px] font-medium">{t}</span><span className="block text-[13px] text-white/80">{d}</span></span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function Finding({ icon: Icon, title, text, to }: { icon: typeof Wind; title: string; text: string; to: string }) {
  return (
    <li>
      <Link to={to} className="group flex h-full gap-3 rounded-xl border border-line p-3.5 transition-colors hover:border-brand/50 hover:bg-sunken">
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brandsoft text-brand"><Icon size={17} /></span>
        <span>
          <span className="flex items-center gap-1 text-[14px] font-medium">{title}<ArrowRight size={14} className="text-brand opacity-0 transition-opacity group-hover:opacity-100" /></span>
          <span className="mt-0.5 block text-[13px] leading-relaxed text-ink2">{text}</span>
        </span>
      </Link>
    </li>
  );
}
