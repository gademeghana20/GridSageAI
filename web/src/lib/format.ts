// Formatting helpers. Hourly arrays are indexed from a UTC start; display is always Europe/Berlin local time.
const TZ = "Europe/Berlin";

export const fmt = (v: number | null | undefined, digits = 1) =>
  v === null || v === undefined || Number.isNaN(v) ? "–" : v.toLocaleString("en-GB", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const pct = (v: number | null | undefined, digits = 1, sign = false) =>
  v === null || v === undefined ? "–" : `${sign && v > 0 ? "+" : ""}${fmt(v, digits)}%`;

export const hourMs = 3600_000;
export const utcAt = (startUtc: string, i: number) => new Date(Date.parse(startUtc) + i * hourMs);

const dtf = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, weekday: "short", day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const df = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, day: "2-digit", month: "short", year: "numeric" });
const dshort = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, weekday: "short", day: "2-digit", month: "short" });
const hm = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "2-digit", minute: "2-digit", hourCycle: "h23" });

export const localDateTime = (d: Date) => dtf.format(d);
export const localDate = (d: Date) => df.format(d);
export const localDayShort = (d: Date) => dshort.format(d);
export const localHM = (d: Date) => hm.format(d);

/** Local calendar date (YYYY-MM-DD) of a UTC instant in Europe/Berlin. */
const ymd = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
export const localYmd = (d: Date) => ymd.format(d);
/** Local (Europe/Berlin) calendar year and month (1-12) of a UTC instant. */
export const localYearMonth = (d: Date) => { const s = ymd.format(d); return { year: Number(s.slice(0, 4)), month: Number(s.slice(5, 7)) }; };

export const isoDateLabel = (s: string) => df.format(new Date(`${s}T12:00:00Z`));
/** Round axis bounds outward to a step and list the ticks, e.g. niceAxis(37.2, 68.4, 5) -> [35, 40, ..., 70]. */
export function niceAxis(min: number, max: number, step: number) {
  const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step;
  const ticks: number[] = [];
  for (let v = lo; v <= hi + 1e-9; v += step) ticks.push(Math.round(v * 1000) / 1000);
  return { domain: [lo, hi] as [number, number], ticks };
}

export const MONTHS =["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
