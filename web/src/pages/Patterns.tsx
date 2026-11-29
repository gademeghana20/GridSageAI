import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";
import { ChartCard, ChartTooltip, DataTable, ErrorState, Insight, LegendItems, Loading, PageHeader } from "../components/ui";
import { useData, type PatternsData } from "../lib/data";
import { DOW, fmt, MONTHS, niceAxis } from "../lib/format";
import { useChartColors } from "../lib/theme";

export default function Patterns() {
  const { data, error } = useData<PatternsData>("patterns");
  const c = useChartColors();
  const [from, setFrom] = useState(2015);
  const [to, setTo] = useState(2020);

  const agg = useMemo(() => {
    if (!data) return null;
    const inRange = (y: number) => y >= from && y <= to;
    const prof = Array.from({ length: 24 }, (_, hr) => ({ hour: hr, wd: [0, 0], we: [0, 0] }));
    data.profile.filter((r) => inRange(r[0])).forEach(([, w, hr, s, n]) => { const t = w ? prof[hr].we : prof[hr].wd; t[0] += s; t[1] += n; });
    const profile = prof.map((p) => ({ hour: p.hour, weekday: p.wd[1] ? p.wd[0] / p.wd[1] / 1000 : null, weekend: p.we[1] ? p.we[0] / p.we[1] / 1000 : null }));
    const wk = Array.from({ length: 7 }, () => [0, 0]);
    data.weekday.filter((r) => inRange(r[0])).forEach(([, dw, s, n]) => { wk[dw][0] += s; wk[dw][1] += n; });
    const weekday = wk.map(([s, n], i) => ({ day: DOW[i], gw: n ? s / n / 1000 : 0, weekend: i >= 5 }));
    const hm = Array.from({ length: 12 }, () => Array.from({ length: 24 }, () => [0, 0]));
    data.heatmap.filter((r) => inRange(r[0])).forEach(([, m, hr, s, n]) => { hm[m - 1][hr][0] += s; hm[m - 1][hr][1] += n; });
    const heat = hm.map((row) => row.map(([s, n]) => (n ? s / n / 1000 : null)));
    const hours = data.profile.filter((r) => inRange(r[0])).reduce((a, r) => a + r[4], 0);
    return { profile, weekday, heat, hours };
  }, [data, from, to]);

  if (error) return <ErrorState message={error} />;
  if (!data || !agg) return <Loading />;
  const peakWd = agg.profile.reduce((a, b) => ((b.weekday ?? 0) > (a.weekday ?? 0) ? b : a));
  const profVals = agg.profile.flatMap((p) => [p.weekday, p.weekend]).filter((v): v is number => v !== null);
  const profAxis = niceAxis(Math.min(...profVals), Math.max(...profVals), 5);
  const flat = agg.heat.flat().filter((v): v is number => v !== null);
  const [lo, hi] = [Math.min(...flat), Math.max(...flat)];

  return (
    <>
      <PageHeader eyebrow="Demand patterns" title="When does Germany use electricity?">
        Demand follows three overlapping cycles — daily, weekly and seasonal. Choose a year range to compare periods.
      </PageHeader>

      <div className="card mb-5 flex flex-wrap items-center gap-3 p-3 sm:p-4">
        <span className="label">Years</span>
        <YearSelect label="From" value={from} years={data.years.filter((y) => y <= to)} onChange={setFrom} />
        <span className="text-muted">–</span>
        <YearSelect label="To" value={to} years={data.years.filter((y) => y >= from)} onChange={setTo} />
        <span className="chip ml-auto tnum">{fmt(agg.hours, 0)} hours selected{to === 2020 ? " · 2020 = Jan–Sep" : ""}</span>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <ChartCard title="A typical day" subtitle="Average load by local hour, GW"
          footnote={`Weekday demand peaks around ${peakWd.hour}:00.`}
          table={<DataTable columns={[{ key: "h", label: "Hour" }, { key: "wd", label: "Weekday GW", align: "right" }, { key: "we", label: "Weekend GW", align: "right" }]}
            rows={agg.profile.map((p) => ({ h: `${p.hour}:00`, wd: fmt(p.weekday, 1), we: fmt(p.weekend, 1) }))} />}>
          <div className="mb-2"><LegendItems items={[{ label: "Weekday", color: c.c1 }, { label: "Weekend", color: c.c2, dashed: true }]} /></div>
          <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={260}>
            <LineChart data={agg.profile} margin={{ top: 5, right: 8, left: -12, bottom: 0 }}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="hour" ticks={[0, 3, 6, 9, 12, 15, 18, 21]} tickFormatter={(h: number) => `${h}:00`} tickLine={false} />
              <YAxis domain={profAxis.domain} ticks={profAxis.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false} axisLine={false} width={40} />
              <Tooltip content={<ChartTooltip labelFormat={(l) => `${l}:00 local time`} format={(v) => `${fmt(v, 1)} GW`} />} />
              <Line dataKey="weekday" name="Weekday" stroke={c.c1} strokeWidth={2.2} dot={false} isAnimationActive={false} />
              <Line dataKey="weekend" name="Weekend" stroke={c.c2} strokeWidth={2.2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer></div>
        </ChartCard>

        <ChartCard title="Average load by weekday" subtitle="Mean of daily averages, GW (complete days)"
          footnote="Sunday is the quietest day."
          table={<DataTable columns={[{ key: "d", label: "Day" }, { key: "v", label: "GW", align: "right" }]}
            rows={agg.weekday.map((w) => ({ d: w.day, v: fmt(w.gw, 1) }))} />}>
          <div className="mb-2"><LegendItems items={[{ label: "Weekday", color: c.c1 }, { label: "Weekend", color: c.c2 }]} /></div>
          <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={260}>
            <BarChart data={agg.weekday} margin={{ top: 5, right: 8, left: -12, bottom: 0 }}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="day" tickLine={false} />
              <YAxis tickLine={false} axisLine={false} width={40} />
              <Tooltip cursor={{ fill: "var(--grid)", fillOpacity: 0.4 }} content={<ChartTooltip format={(v) => `${fmt(v, 1)} GW`} />} />
              <Bar dataKey="gw" name="Average load" radius={[4, 4, 0, 0]} maxBarSize={44} isAnimationActive={false}>
                {agg.weekday.map((w) => <Cell key={w.day} fill={w.weekend ? c.c2 : c.c1} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer></div>
        </ChartCard>
      </div>

      <ChartCard className="mt-5" title="Load by hour and month" subtitle="Average load, GW"
        footnote="Highest on winter days, lowest on summer nights.">
        <Heatmap heat={agg.heat} lo={lo} hi={hi} seq={c.seq} />
      </ChartCard>

      <ChartCard className="mt-5" title="What moves the price?"
        subtitle="Day-ahead price vs load and residual load (load − wind − solar) · Sep 2018 – Sep 2020"
        footnote="Price data starts in Sep 2018, so the year filter does not apply here.">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <PriceScatter title="Price vs total load" rho={data.price.rhoLoad} xKey={0} xLabel="Load, GW" color={c.c1} data={data.price.sample} />
          <PriceScatter title="Price vs residual load" rho={data.price.rhoResidual} xKey={1} xLabel="Residual load, GW" color={c.c2} data={data.price.sample} />
        </div>
        <div className="mt-4"><Insight>
          Prices fall when wind and solar cover more of demand: they follow residual load (rank correlation
          <b> {fmt(data.price.rhoResidual, 2)}</b>) far more than total load (<b>{fmt(data.price.rhoLoad, 2)}</b>).
        </Insight></div>
      </ChartCard>
    </>
  );
}

function YearSelect({ label, value, years, onChange }: { label: string; value: number; years: number[]; onChange: (v: number) => void }) {
  return (
    <label className="flex items-center gap-2 text-sm text-ink2">
      <span className="sr-only">{label}</span>
      <select value={value} onChange={(e) => onChange(Number(e.target.value))}
        className="rounded-lg border border-line bg-surface px-2.5 py-1.5 text-sm text-ink focus:outline-none focus:ring-2 focus:ring-brand/40">
        {years.map((y) => <option key={y} value={y}>{y}</option>)}
      </select>
    </label>
  );
}

function Heatmap({ heat, lo, hi, seq }: { heat: (number | null)[][]; lo: number; hi: number; seq: string[] }) {
  const [hover, setHover] = useState<{ m: number; h: number } | null>(null);
  const colorFor = (v: number | null) => v === null ? "transparent" : seq[Math.min(seq.length - 1, Math.floor(((v - lo) / (hi - lo || 1)) * seq.length))];
  const hv = hover ? heat[hover.m][hover.h] : null;
  return (
    <div>
      <div className="overflow-x-auto">
        <div className="min-w-[640px]">
          <div className="grid gap-[2px]" style={{ gridTemplateColumns: "36px repeat(24, minmax(0, 1fr))" }} onMouseLeave={() => setHover(null)}>
            {heat.map((row, m) => [
              <div key={`l${m}`} className="flex items-center text-[11px] text-ink2">{MONTHS[m]}</div>,
              ...row.map((v, h) => (
                <div key={`${m}-${h}`} onMouseEnter={() => setHover({ m, h })}
                  className="h-[22px] rounded-[3px] outline-offset-1 hover:outline hover:outline-2 hover:outline-[color:var(--cink)]"
                  style={{ background: colorFor(v) }} aria-label={`${MONTHS[m]} ${h}:00 ${fmt(v, 1)} GW`} role="img" />
              )),
            ])}
            <div />
            {Array.from({ length: 24 }, (_, h) => (
              <div key={`x${h}`} className="pt-1 text-center text-[10px] text-muted">{h % 3 === 0 ? h : ""}</div>
            ))}
          </div>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-[11px] text-muted">
          {fmt(lo, 0)} GW
          <div className="flex h-2.5 w-40 overflow-hidden rounded">{seq.map((s) => <div key={s} className="flex-1" style={{ background: s }} />)}</div>
          {fmt(hi, 0)} GW
        </div>
        <div className="tnum min-h-[18px] text-xs text-ink2">
          {hover ? <>{MONTHS[hover.m]}, {hover.h}:00–{hover.h + 1}:00 · <b className="text-ink">{fmt(hv, 1)} GW</b></> : "Local hour →"}
        </div>
      </div>
    </div>
  );
}

function PriceScatter({ title, rho, xKey, xLabel, color, data }: {
  title: string; rho: number; xKey: 0 | 1; xLabel: string; color: string; data: [number, number, number][];
}) {
  const pts = useMemo(() => data.map((d) => ({ x: d[xKey], y: d[2] })), [data, xKey]);
  const xa = niceAxis(Math.min(...pts.map((p) => p.x)), Math.max(...pts.map((p) => p.x)), 10);
  const ya = niceAxis(Math.min(...pts.map((p) => p.y)), Math.max(...pts.map((p) => p.y)), 50);
  return (
    <div>
      <div className="mb-1 text-[13px] font-medium">{title} <span className="font-normal text-muted">· rank correlation {fmt(rho, 2)}</span></div>
      <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={260}>
        <ScatterChart margin={{ top: 8, right: 8, left: -8, bottom: 14 }}>
          <CartesianGrid />
          <XAxis type="number" dataKey="x" name={xLabel} domain={xa.domain} ticks={xa.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false}
            label={{ value: xLabel, position: "insideBottom", offset: -8, style: { fill: "var(--axis)", fontSize: 11 } }} />
          <YAxis type="number" dataKey="y" name="Price" domain={ya.domain} ticks={ya.ticks} tickLine={false} axisLine={false} width={44}
            label={{ value: "EUR/MWh", angle: -90, position: "insideLeft", offset: 12, style: { fill: "var(--axis)", fontSize: 11 } }} />
          <ZAxis range={[14, 14]} />
          <Tooltip cursor={{ strokeDasharray: "3 3" }} content={({ active, payload }) => active && payload?.length ? (
            <div className="rounded-lg border border-line px-3 py-2 text-xs shadow-lg" style={{ background: "var(--tooltip-bg)" }}>
              <div>{xLabel}: <b>{fmt(payload[0].payload.x, 1)}</b></div><div>Price: <b>{fmt(payload[0].payload.y, 1)} EUR/MWh</b></div>
            </div>) : null} />
          <Scatter data={pts} fill={color} fillOpacity={0.35} isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer></div>
    </div>
  );
}
