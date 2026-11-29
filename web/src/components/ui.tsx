import { useEffect, useState, type ReactNode } from "react";
import { Info, Loader2 } from "lucide-react";
import { Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, YAxis } from "recharts";
import clsx from "clsx";
import { fmt } from "../lib/format";

export function PageHeader({ title, eyebrow, children, actions }: { title: string; eyebrow?: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div>
        {eyebrow && <div className="panel-label mb-2 flex items-center gap-2 text-brand"><span className="glow-dot" />{eyebrow}</div>}
        <h1 className="text-[30px] font-semibold leading-tight tracking-tight sm:text-[34px]">{title}</h1>
        {children && <p className="mt-2 max-w-3xl text-[15px] leading-relaxed text-ink2">{children}</p>}
      </div>
      {actions}
    </header>
  );
}

export function SectionTitle({ children, actions }: { children: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-3 mt-9 flex flex-wrap items-center justify-between gap-3 first:mt-0">
      <h2 className="flex items-center gap-3 font-mono text-[12px] font-medium uppercase tracking-[0.14em] text-ink2">
        <span className="h-px w-6 bg-brand" />{children}
      </h2>
      {actions}
    </div>
  );
}

/** Tiny trend line for KPI panels. */
function Sparkline({ values, color }: { values: number[]; color: string }) {
  const data = values.map((v, i) => ({ i, v }));
  return (
    <div className="h-9 w-24">
      <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 4, right: 2, bottom: 4, left: 2 }}>
          <YAxis hide domain={["dataMin", "dataMax"]} />
          <Line dataKey="v" stroke={color} strokeWidth={1.8} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer></div>
    </div>
  );
}

export function Kpi({ label, value, unit, note, help, big = false, trend, trendColor }: {
  label: string; value: string; unit?: string; note?: ReactNode; help?: string; big?: boolean; trend?: number[]; trendColor?: string;
}) {
  return (
    <div className="card overflow-hidden p-5">
      <span className="pointer-events-none absolute left-0 top-0 h-full w-[2px] bg-brand/70" />
      <div className="flex items-center gap-1.5 panel-label">
        {label}
        {help && <span title={help} className="cursor-help normal-case"><Info size={13} /></span>}
      </div>
      <div className="mt-3 flex items-end justify-between gap-3">
        <div className="flex items-baseline gap-1.5">
          <span className={clsx("tnum font-mono font-medium leading-none tracking-tight", big ? "text-[38px]" : "text-[28px]")}>{value}</span>
          {unit && <span className="font-mono text-[13px] text-muted">{unit}</span>}
        </div>
        {trend && trend.length > 1 && <Sparkline values={trend} color={trendColor ?? "var(--c1)"} />}
      </div>
      {note && <div className="mt-2.5 text-[13px] text-muted">{note}</div>}
    </div>
  );
}

export function ChartCard({ title, subtitle, children, table, actions, footnote, className }: {
  title: string; subtitle?: string; children: ReactNode; table?: ReactNode; actions?: ReactNode; footnote?: ReactNode; className?: string;
}) {
  const [showTable, setShowTable] = useState(false);
  return (
    <section className={clsx("card flex flex-col", className)}>
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-5 py-4">
        <div>
          <h3 className="text-[16px] font-semibold tracking-tight">{title}</h3>
          {subtitle && <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wider text-muted">{subtitle}</p>}
        </div>
        <div className="flex max-w-full items-center gap-2">
          {actions}
          {table && (
            <button className="rounded border border-line px-2.5 py-1 font-mono text-[11px] uppercase tracking-wider text-ink2 transition-colors hover:border-brand/60 hover:text-ink"
              onClick={() => setShowTable((v) => !v)} aria-pressed={showTable}>
              {showTable ? "Chart" : "Table"}
            </button>
          )}
        </div>
      </div>
      <div className="flex-1 p-5">{showTable && table ? <div className="max-h-[380px] overflow-auto">{table}</div> : children}</div>
      {footnote && <div className="border-t border-line px-5 py-3 text-[13px] leading-relaxed text-muted">{footnote}</div>}
    </section>
  );
}

export function Insight({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "caution" }) {
  return (
    <div className={clsx("rounded-md border border-line border-l-2 bg-surface px-5 py-4 text-[14px] leading-relaxed text-ink2",
      tone === "caution" ? "border-l-brand" : "border-l-muted")}>
      {children}
    </div>
  );
}

/** Segmented control: squared tabs, active tab filled with a soft brand tint. */
export function Segmented<T extends string | number>({ value, options, onChange, ariaLabel }: {
  value: T; options: { value: T; label: string }[]; onChange: (v: T) => void; ariaLabel: string;
}) {
  return (
    <div role="radiogroup" aria-label={ariaLabel} className="inline-flex max-w-full overflow-x-auto rounded border border-line bg-surface p-0.5">
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button key={String(o.value)} role="radio" aria-checked={on} onClick={() => onChange(o.value)}
            className={clsx("shrink-0 rounded-sm px-3 py-1 font-mono text-[12px] transition-colors",
              on ? "bg-brand text-onbrand" : "text-ink2 hover:text-ink")}
            style={on ? { boxShadow: "0 0 14px rgb(var(--glow) / 0.35)" } : undefined}>
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

export function DataTable({ columns, rows }: { columns: { key: string; label: string; align?: "left" | "right" }[]; rows: Record<string, ReactNode>[] }) {
  return (
    <table className="w-full border-collapse text-[13px]">
      <thead className="sticky top-0 bg-surface">
        <tr>{columns.map((c) => (
          <th key={c.key} scope="col" className={clsx("border-b border-brand/50 px-3 py-2 font-mono text-[11px] font-medium uppercase tracking-wider text-muted",
            c.align === "right" ? "text-right" : "text-left")}>{c.label}</th>
        ))}</tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-b border-line last:border-0 hover:bg-sunken/70">
            {columns.map((c) => (
              <td key={c.key} className={clsx("tnum px-3 py-2", c.align === "right" ? "text-right font-mono" : "text-left")}>{r[c.key]}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Donut with the total in the centre and a legend listing value and share. */
export function Donut({ items, centerLabel, format = (v) => fmt(v, 0), pctDigits = 0 }: {
  items: { label: string; value: number; color: string; note?: string }[]; centerLabel: string;
  format?: (v: number) => string; pctDigits?: number;
}) {
  const total = items.reduce((a, b) => a + b.value, 0);
  return (
    <div className="flex flex-col items-center gap-5 sm:flex-row sm:items-center">
      <div className="relative h-[168px] w-[168px] shrink-0">
        <div aria-hidden="true" className="h-full w-full"><ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={items} dataKey="value" nameKey="label" innerRadius={56} outerRadius={80} startAngle={90} endAngle={-270} rootTabIndex={-1}
              stroke="var(--tooltip-bg)" strokeWidth={2} isAnimationActive={false}>
              {items.map((i) => <Cell key={i.label} fill={i.color} />)}
            </Pie>
            <Tooltip content={({ active, payload }) => active && payload?.length ? (
              <div className="rounded border border-line px-3 py-2 text-xs shadow-lg" style={{ background: "var(--tooltip-bg)" }}>
                <b>{payload[0].name}</b>: {format(Number(payload[0].value))} ({fmt(Number(payload[0].value) / total * 100, pctDigits)}%)
              </div>) : null} />
          </PieChart>
        </ResponsiveContainer></div>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div><div className="tnum font-mono text-[26px] font-medium leading-none">{format(total)}</div><div className="panel-label mt-1.5">{centerLabel}</div></div>
        </div>
      </div>
      <ul className="w-full space-y-2.5 text-[14px]">
        {items.map((i) => (
          <li key={i.label} className="flex items-start gap-2.5">
            <span className="mt-1 h-3 w-3 shrink-0 rounded-sm" style={{ background: i.color }} />
            <span className="flex-1">{i.label}{i.note && <span className="block text-[11px] text-muted">{i.note}</span>}</span>
            <span className="tnum w-14 text-right font-mono">{format(i.value)}</span>
            <span className="tnum w-14 text-right font-mono text-ink2">{fmt(i.value / total * 100, pctDigits)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Horizontal bar list with labels and values. */
export function BarList({ items, color, format }: { items: { label: string; value: number }[]; color: string; format: (v: number) => string }) {
  const max = Math.max(...items.map((i) => i.value), 1);
  return (
    <ul className="space-y-3.5">
      {items.map((i) => (
        <li key={i.label} className="grid grid-cols-[minmax(90px,140px)_1fr] items-center gap-3 text-[14px]">
          <span className="font-mono text-[12px] text-ink2">{i.label}</span>
          <span className="flex items-center gap-2">
            <span className="h-2.5 rounded-sm" style={{ width: `${Math.max(i.value / max * 100, 0.5)}%`, background: color, boxShadow: `0 0 10px ${color}55` }} />
            <span className="tnum shrink-0 font-mono text-[12px]">{format(i.value)}</span>
          </span>
        </li>
      ))}
    </ul>
  );
}

/** True on phone-width screens; used to thin out dense axis labels. */
export function useNarrow(px = 640) {
  const q = `(max-width: ${px}px)`;
  const [narrow, setNarrow] = useState(() => window.matchMedia(q).matches);
  useEffect(() => {
    const m = window.matchMedia(q);
    const f = () => setNarrow(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [q]);
  return narrow;
}

export function Loading() {
  return <div className="flex items-center gap-2 py-24 font-mono text-sm text-muted"><Loader2 className="animate-spin" size={16} />Loading data…</div>;
}
export function ErrorState({ message }: { message: string }) {
  return <div className="card p-6 text-sm text-ink2">Could not load data: {message}</div>;
}

/** Recharts tooltip with theme-aware styling. Values come pre-formatted via `format`. */
export function ChartTooltip({ active, payload, label, labelFormat, format }: {
  active?: boolean; payload?: { name: string; value: number | null; color: string; dataKey: string }[]; label?: string | number;
  labelFormat?: (l: string | number) => string; format?: (v: number, key: string) => string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded border border-line px-3 py-2 text-xs shadow-lg" style={{ background: "var(--tooltip-bg)" }}>
      <div className="mb-1.5 font-mono text-[11px] text-muted">{labelFormat && label !== undefined ? labelFormat(label) : label}</div>
      {payload.filter((p) => p.value !== null && p.value !== undefined).map((p) => (
        <div key={p.dataKey} className="flex items-center justify-between gap-5 text-ink2">
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: p.color }} />{p.name}</span>
          <span className="tnum font-mono font-medium text-ink">{format ? format(p.value as number, p.dataKey) : p.value}</span>
        </div>
      ))}
    </div>
  );
}

export function LegendItems({ items }: { items: { label: string; color: string; dashed?: boolean }[] }) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-ink2">
      {items.map((i) => (
        <span key={i.label} className="flex items-center gap-1.5">
          <svg width="18" height="4" aria-hidden><line x1="0" y1="2" x2="18" y2="2" stroke={i.color} strokeWidth="2.5" strokeDasharray={i.dashed ? "4 3" : undefined} /></svg>
          {i.label}
        </span>
      ))}
    </div>
  );
}
