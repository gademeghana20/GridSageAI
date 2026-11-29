import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import clsx from "clsx";
import { ChartCard, ChartTooltip, DataTable, ErrorState, Insight, Kpi, LegendItems, Loading, PageHeader, Segmented, useNarrow } from "../components/ui";
import { MODEL_NAMES, useData, type ForecastingData, type ModelKey } from "../lib/data";
import { fmt, localDateTime, localDayShort, localYmd, MONTHS, niceAxis, utcAt } from "../lib/format";
import { useChartColors } from "../lib/theme";

type Fold = "test_2019" | "test_2020";
const SELECTABLE: ModelKey[] = ["gradient_boosting", "entsoe_day_ahead", "hybrid_entsoe_plus_gb", "seasonal_naive_168h", "ridge"];

export default function Forecasting() {
  const { data, error } = useData<ForecastingData>("forecasting");
  const c = useChartColors();
  const narrow = useNarrow();
  const [fold, setFold] = useState<Fold>("test_2019");
  const [week, setWeek] = useState<Record<Fold, string>>({ test_2019: "2019-02-04", test_2020: "2020-03-16" });
  const [shown, setShown] = useState<ModelKey[]>(["gradient_boosting", "entsoe_day_ahead"]);
  const colorOf: Record<string, string> = { actual: c.ink, gradient_boosting: c.c1, entsoe_day_ahead: c.c2, hybrid_entsoe_plus_gb: c.c3, seasonal_naive_168h: c.c4, ridge: c.muted };

  const f = data?.folds[fold];
  const dayIndex = useMemo(() => {
    const m = new Map<string, number>();
    if (!f) return m;
    for (let i = 0; i < f.actual.length; i++) { const k = localYmd(utcAt(f.startUtc, i)); if (!m.has(k)) m.set(k, i); }
    return m;
  }, [f]);
  const days = useMemo(() => [...dayIndex.keys()], [dayIndex]);

  const weekData = useMemo(() => {
    if (!f) return [];
    const i0 = dayIndex.get(week[fold]) ?? 0;
    return Array.from({ length: Math.min(168, f.actual.length - i0) }, (_, j) => {
      const i = i0 + j;
      const row: Record<string, number | null | Date> = { t: utcAt(f.startUtc, i), actual: f.actual[i] === null ? null : f.actual[i]! / 1000 };
      SELECTABLE.forEach((m) => { const v = f[m][i]; row[m] = v === null ? null : v / 1000; });
      return row;
    });
  }, [f, dayIndex, week, fold]);

  if (error) return <ErrorState message={error} />;
  if (!data || !f) return <Loading />;
  const metrics = data.metrics.filter((m) => m.fold === fold).sort((a, b) => a.mape - b.mape);
  const ours = metrics.find((m) => m.model === "gradient_boosting")!;
  const off = metrics.find((m) => m.model === "entsoe_day_ahead")!;
  const val = data.metrics.filter((m) => m.fold === "validation");
  const valOurs = val.find((m) => m.model === "gradient_boosting")!, valOff = val.find((m) => m.model === "entsoe_day_ahead")!;
  const maxMape = Math.max(...metrics.map((m) => m.mape));
  const barAxis = niceAxis(0, maxMape, maxMape > 8 ? 2 : 1);
  const monAxis = niceAxis(0, Math.max(...f.monthly.flatMap((x) => [x.ours, x.entsoe])), 1);
  const wkVals = weekData.flatMap((r) => ["actual", ...shown].map((k) => r[k] as number | null)).filter((v): v is number => v !== null);
  const wkAxis = niceAxis(Math.min(...wkVals), Math.max(...wkVals), 5);
  const monthLabel = (m: string, long = false) => long ? `${MONTHS[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}` : MONTHS[Number(m.slice(5, 7)) - 1];
  const toggle = (m: ModelKey) => setShown((s) => s.includes(m) ? s.filter((x) => x !== m) : s.length >= 3 ? s : [...s, m]);

  return (
    <>
      <PageHeader eyebrow="Day-ahead forecasting" title="Predicting tomorrow's demand, hour by hour">
        A back-test on history: every model forecasts all 24 hours of the next day using only demand known up to the end of
        the day before yesterday, and is scored on a year it never saw during training.
      </PageHeader>

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <Segmented ariaLabel="Test period" value={fold} onChange={setFold}
          options={[{ value: "test_2019", label: "2019 · test year" }, { value: "test_2020", label: "Jan–Sep 2020 · COVID-19 period" }]} />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Kpi label="GridSage model error" value={fmt(ours.mape, 2)} unit="% MAPE" help="Mean absolute percentage error, lower is better."
          note="Gradient boosting" />
        <Kpi label="Official ENTSO-E forecast" value={fmt(off.mape, 2)} unit="% MAPE"
          note={<>Ran {fmt(-off.bias / 1000, 2)} GW low on average</>} />
        <Kpi label="2018 validation year" value={fmt(valOurs.mape, 2)} unit="% MAPE" note={<>ENTSO-E: {fmt(valOff.mape, 2)}%</>} />
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-5">
        <ChartCard className="xl:col-span-2" title="Error by model" subtitle="MAPE %, lower is better"
          table={<DataTable columns={[{ key: "m", label: "Model" }, { key: "mape", label: "MAPE %", align: "right" }, { key: "mae", label: "MAE MW", align: "right" }, { key: "hol", label: "Holidays %", align: "right" }]}
            rows={metrics.map((m) => ({ m: MODEL_NAMES[m.model], mape: fmt(m.mape, 2), mae: fmt(m.mae, 0), hol: fmt(m.mapeHolidays, 2) }))} />}>
          <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={300}>
            <BarChart data={metrics.map((m) => ({ ...m, name: MODEL_NAMES[m.model] }))} layout="vertical" margin={{ top: 0, right: 46, left: 4, bottom: 0 }}>
              <CartesianGrid horizontal={false} />
              <XAxis type="number" domain={barAxis.domain} ticks={barAxis.ticks} tickLine={false} unit="%" />
              <YAxis type="category" dataKey="name" width={170} tickLine={false} axisLine={false} />
              <Tooltip cursor={{ fill: "var(--grid)", fillOpacity: 0.4 }} content={<ChartTooltip format={(v) => `${fmt(v, 2)}%`} />} />
              <Bar dataKey="mape" name="MAPE" radius={[0, 4, 4, 0]} maxBarSize={20} isAnimationActive={false}>
                {metrics.map((m) => <Cell key={m.model} fill={m.model === "gradient_boosting" ? c.c1 : m.model === "entsoe_day_ahead" ? c.c2 : c.muted} />)}
                <LabelList dataKey="mape" position="right" formatter={(v: number) => `${fmt(v, 2)}%`} style={{ fill: c.axis, fontSize: 11 }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer></div>
        </ChartCard>

        <ChartCard className="xl:col-span-3" title="Error by month" subtitle="MAPE %, GridSage vs official forecast"
          table={<DataTable columns={[{ key: "m", label: "Month" }, { key: "o", label: "GridSage %", align: "right" }, { key: "e", label: "ENTSO-E %", align: "right" }]}
            rows={f.monthly.map((x) => ({ m: x.month, o: fmt(x.ours, 2), e: fmt(x.entsoe, 2) }))} />}>
          <div className="mb-2"><LegendItems items={[{ label: "GridSage", color: c.c1 }, { label: "ENTSO-E official", color: c.c2, dashed: true }]} /></div>
          <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={276}>
            <LineChart data={f.monthly} margin={{ top: 5, right: 12, left: -14, bottom: 0 }}>
              <CartesianGrid vertical={false} />
              <XAxis dataKey="month" tickLine={false} tickFormatter={(m: string) => monthLabel(m)} />
              <YAxis domain={monAxis.domain} ticks={monAxis.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false} axisLine={false} unit="%" />
              <Tooltip content={<ChartTooltip labelFormat={(l) => monthLabel(String(l), true)} format={(v) => `${fmt(v, 2)}%`} />} />
              <Line dataKey="ours" name="GridSage" stroke={c.c1} strokeWidth={2.2} dot={{ r: 3.5, fill: c.c1, strokeWidth: 0 }} isAnimationActive={false} />
              <Line dataKey="entsoe" name="ENTSO-E official" stroke={c.c2} strokeWidth={2.2} strokeDasharray="6 4" dot={{ r: 3.5, fill: c.c2, strokeWidth: 0 }} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer></div>
        </ChartCard>
      </div>

      <ChartCard className="mt-5" title="Actual vs forecast for one week" subtitle="Hourly load, GW"
        actions={
          <select aria-label="Week starting" value={week[fold]} onChange={(e) => setWeek((w) => ({ ...w, [fold]: e.target.value }))}
            className="rounded-lg border border-line bg-surface px-2.5 py-1 text-[13px] text-ink focus:outline-none focus:ring-2 focus:ring-brand/40">
            {days.filter((_, i) => i <= days.length - 7).map((d) => <option key={d} value={d}>Week from {d}</option>)}
          </select>}>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="chip" style={{ borderColor: c.ink }}><span className="h-2 w-2 rounded-full" style={{ background: c.ink }} />Actual</span>
          {SELECTABLE.map((m) => (
            <button key={m} onClick={() => toggle(m)} aria-pressed={shown.includes(m)}
              className={clsx("chip transition-colors", shown.includes(m) ? "text-ink" : "text-muted hover:text-ink")}
              style={shown.includes(m) ? { borderColor: colorOf[m] } : undefined}>
              <span className="h-2 w-2 rounded-full" style={{ background: colorOf[m] }} />{MODEL_NAMES[m]}
            </button>
          ))}
        </div>
        <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height={320}>
          <LineChart data={weekData} margin={{ top: 5, right: 12, left: -12, bottom: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="t" tickFormatter={(d: Date) => localDayShort(d)} interval={narrow ? 47 : 23} tickLine={false} padding={{ left: 24 }} />
            <YAxis domain={wkAxis.domain} ticks={wkAxis.ticks} tickFormatter={(v: number) => fmt(v, 0)} tickLine={false} axisLine={false} width={40} />
            <Tooltip content={<ChartTooltip labelFormat={(l) => localDateTime(l as unknown as Date)} format={(v) => `${fmt(v, 1)} GW`} />} />
            <Line dataKey="actual" name="Actual" stroke={c.ink} strokeWidth={2.2} dot={false} isAnimationActive={false} />
            {shown.map((m) => <Line key={m} dataKey={m} name={MODEL_NAMES[m]} stroke={colorOf[m]} strokeWidth={1.8} strokeDasharray={m === "gradient_boosting" ? undefined : "6 4"} dot={false} isAnimationActive={false} />)}
          </LineChart>
        </ResponsiveContainer></div>
      </ChartCard>

      <div className="mt-5">
        <Insight tone="caution">
          <b>Read with care.</b> In 2019 the official forecast ran low by {fmt(-off.bias / 1000, 1)} GW on average, which explains much of the gap.
          Our model uses no weather data and is weaker on public holidays ({fmt(ours.mapeHolidays, 1)}% error).
        </Insight>
      </div>
    </>
  );
}
