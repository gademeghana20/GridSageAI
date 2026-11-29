import { useEffect, useState, type ReactNode } from "react";
import { Check, Info, Loader2 } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import clsx from "clsx";
import { fmt } from "../lib/format";

export function PageHeader({ title, children, actions }: { title: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-[30px] font-normal leading-tight tracking-tight">{title}</h1>
        {children && <p className="mt-1.5 max-w-3xl text-[15px] leading-relaxed text-ink2">{children}</p>}
      </div>
      {actions}
    </header>
  );
}

export function SectionTitle({ children, actions }: { children: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-3 mt-8 flex flex-wrap items-center justify-between gap-3 first:mt-0">
      <h2 className="text-[21px] font-normal tracking-tight">{children}</h2>
      {actions}
    </div>
  );
}

export function Kpi({ label, value, unit, note, help, big = false }: {
  label: string; value: string; unit?: string; note?: ReactNode; help?: string; big?: boolean;
}) {
  return (
    <div className="card p-5">
      <div className="flex items-center gap-1.5 text-[14px] text-ink2">
        {label}
        {help && <span title={help} className="cursor-help text-muted"><Info size={14} /></span>}
      </div>
      <div className="mt-1.5 flex items-baseline gap-1.5">
        <span className={clsx("tnum font-medium leading-tight tracking-tight", big ? "text-[44px]" : "text-[30px]")}>{value}</span>
        {unit && <span className="text-[15px] text-muted">{unit}</span>}
      </div>
      {note && <div className="mt-1 text-[13px] text-muted">{note}</div>}
    </div>
  );
}

export function ChartCard({ title, subtitle, children, table, actions, footnote, className }: {
  title: string; subtitle?: string; children: ReactNode; table?: ReactNode; actions?: ReactNode; footnote?: ReactNode; className?: string;
}) {
  const [showTable, setShowTable] = useState(false);
  return (
    <section className={clsx("card flex flex-col p-5", className)}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-[19px] font-normal tracking-tight">{title}</h3>
          {subtitle && <p className="mt-0.5 text-[13px] text-muted">{subtitle}</p>}
        </div>
        {actions && <div className="flex max-w-full items-center gap-2">{actions}</div>}
      </div>
      <div className="flex-1">{showTable && table ? <div className="max-h-[380px] overflow-auto rounded-xl">{table}</div> : children}</div>
      {footnote && <div className="mt-3 text-[13px] leading-relaxed text-muted">{footnote}</div>}
      {table && (
        <div className="mt-3">
          <button className="link" onClick={() => setShowTable((v) => !v)} aria-pressed={showTable}>
            {showTable ? "View as chart" : "View as table"}
          </button>
        </div>
      )}
    </section>
  );
}

export function Insight({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "caution" }) {
  return (
    <div className={clsx("rounded-2xl border px-5 py-4 text-[14px] leading-relaxed text-ink2",
      tone === "info" ? "border-line bg-sunken" : "border-brand/40 bg-brandsoft/50")}>
      {children}
    </div>
  );
}

/** Material-style segmented button: outlined pill group, selected segment tinted with a check mark. */
export function Segmented<T extends string | number>({ value, options, onChange, ariaLabel }: {
  value: T; options: { value: T; label: string }[]; onChange: (v: T) => void; ariaLabel: string;
}) {
  return (
    <div role="radiogroup" aria-label={ariaLabel} className="inline-flex max-w-full overflow-x-auto rounded-full border border-ink2/40">
      {options.map((o, i) => {
        const on = o.value === value;
        return (
          <button key={String(o.value)} role="radio" aria-checked={on} onClick={() => onChange(o.value)}
            className={clsx("flex shrink-0 items-center gap-1.5 px-4 py-1.5 text-[13px] font-medium transition-colors",
              i > 0 && "border-l border-ink2/40", on ? "bg-brandsoft text-ink" : "text-ink2 hover:bg-sunken")}>
            {on && <Check size={15} strokeWidth={2.5} />}{o.label}
          </button>
        );
      })}
    </div>
  );
}

export function DataTable({ columns, rows }: { columns: { key: string; label: string; align?: "left" | "right" }[]; rows: Record<string, ReactNode>[] }) {
  return (
    <table className="w-full border-collapse overflow-hidden rounded-xl text-[13px]">
      <thead className="sticky top-0">
        <tr className="bg-brand text-white">{columns.map((c) => (
          <th key={c.key} className={clsx("px-3 py-2.5 font-medium", c.align === "right" ? "text-right" : "text-left")}>{c.label}</th>
        ))}</tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-b border-line last:border-0 even:bg-sunken/60">
            {columns.map((c) => (
              <td key={c.key} className={clsx("tnum px-3 py-2", c.align === "right" ? "text-right" : "text-left")}>{r[c.key]}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Donut with the total in the centre and a legend listing count and share (ResolveIQ style). */
export function Donut({ items, centerLabel, format = (v) => fmt(v, 0), pctDigits = 0 }: {
  items: { label: string; value: number; color: string; note?: string }[]; centerLabel: string;
  format?: (v: number) => string; pctDigits?: number;
}) {
  const total = items.reduce((a, b) => a + b.value, 0);
  return (
    <div className="flex flex-col items-center gap-5 sm:flex-row sm:items-center">
      <div className="relative h-[168px] w-[168px] shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={items} dataKey="value" nameKey="label" innerRadius={52} outerRadius={80} startAngle={90} endAngle={-270}
              stroke="var(--tooltip-bg)" strokeWidth={2} isAnimationActive={false}>
              {items.map((i) => <Cell key={i.label} fill={i.color} />)}
            </Pie>
            <Tooltip content={({ active, payload }) => active && payload?.length ? (
              <div className="rounded-lg border border-line px-3 py-2 text-xs shadow-lg" style={{ background: "var(--tooltip-bg)" }}>
                <b>{payload[0].name}</b>: {format(Number(payload[0].value))} ({fmt(Number(payload[0].value) / total * 100, pctDigits)}%)
              </div>) : null} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div><div className="tnum text-[26px] font-medium leading-none">{format(total)}</div><div className="mt-1 text-[11px] text-muted">{centerLabel}</div></div>
        </div>
      </div>
      <ul className="w-full space-y-2.5 text-[14px]">
        {items.map((i) => (
          <li key={i.label} className="flex items-start gap-2.5">
            <span className="mt-1 h-3 w-3 shrink-0 rounded-[3px]" style={{ background: i.color }} />
            <span className="flex-1">{i.label}{i.note && <span className="block text-[11px] text-muted">{i.note}</span>}</span>
            <span className="tnum w-14 text-right font-medium">{format(i.value)}</span>
            <span className="tnum w-12 text-right text-ink2">{fmt(i.value / total * 100, pctDigits)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Horizontal bar list with labels and values (like "How long open incidents have waited"). */
export function BarList({ items, color, format }: { items: { label: string; value: number }[]; color: string; format: (v: number) => string }) {
  const max = Math.max(...items.map((i) => i.value), 1);
  return (
    <ul className="space-y-3">
      {items.map((i) => (
        <li key={i.label} className="grid grid-cols-[minmax(90px,150px)_1fr] items-center gap-3 text-[14px]">
          <span className="text-ink2">{i.label}</span>
          <span className="flex items-center gap-2 border-l border-line pl-2">
            <span className="h-3.5 rounded-r" style={{ width: `${Math.max(i.value / max * 100, 0.5)}%`, background: color }} />
            <span className="tnum shrink-0 text-[13px]">{format(i.value)}</span>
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
  return <div className="flex items-center gap-2 py-24 text-sm text-muted"><Loader2 className="animate-spin" size={16} />Loading data…</div>;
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
    <div className="rounded-xl border border-line px-3 py-2 text-xs shadow-lg" style={{ background: "var(--tooltip-bg)" }}>
      <div className="mb-1.5 font-medium text-ink">{labelFormat && label !== undefined ? labelFormat(label) : label}</div>
      {payload.filter((p) => p.value !== null && p.value !== undefined).map((p) => (
        <div key={p.dataKey} className="flex items-center justify-between gap-5 text-ink2">
          <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: p.color }} />{p.name}</span>
          <span className="tnum font-medium text-ink">{format ? format(p.value as number, p.dataKey) : p.value}</span>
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
