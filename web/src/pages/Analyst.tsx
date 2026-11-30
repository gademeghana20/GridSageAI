import { useEffect, useRef, useState } from "react";
import { ArrowUp, Bot, Database, Eye, Loader2, ShieldCheck, Sparkles, User } from "lucide-react";
import clsx from "clsx";
import { PageHeader } from "../components/ui";
import { API_URL } from "../lib/data";

const EXAMPLES = [
  "Why was demand so low on 20 June 2019?",
  "How did April 2020 compare with April 2019?",
  "Which day had the highest peak demand, and when?",
  "How accurate was the GridSage forecast in 2019 compared with ENTSO-E?",
  "What anomalies were found in September 2015?",
];
const TOOL_LABELS: Record<string, string> = {
  day_summary: "Day summary", period_summary: "Period statistics", compare_periods: "Period comparison",
  hourly_profile: "Hourly profile", yearly_kpis: "Yearly figures", forecast_accuracy: "Forecast accuracy",
  list_anomalies: "Unusual events", top_days: "Top days", dataset_info: "Dataset facts",
};

interface ToolCall { name: string; arguments: Record<string, unknown>; error: string | null }
interface Msg { role: "user" | "assistant"; content: string; tools?: ToolCall[]; failed?: boolean }
type Status = "checking" | "ready" | "no-key" | "offline" | "not-deployed";

export default function Analyst() {
  const [status, setStatus] = useState<Status>(API_URL ? "checking" : "not-deployed");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!API_URL) return;
    fetch(`${API_URL}/health`).then((r) => r.json()).then((h) => setStatus(h.ai_configured ? "ready" : "no-key")).catch(() => setStatus("offline"));
  }, []);
  // Braces matter: newer browsers return a Promise from scrollIntoView, and React would treat a returned value
  // as the effect's clean-up function (crash). Only scroll once a conversation exists.
  useEffect(() => {
    if (msgs.length > 0) endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [msgs, busy]);

  async function ask(q: string) {
    const question = q.trim();
    if (!question || busy || status !== "ready") return;
    const history = msgs.filter((m) => !m.failed).slice(-10).map(({ role, content }) => ({ role, content }));
    setMsgs((m) => [...m, { role: "user", content: question }]);
    setInput("");
    setBusy(true);
    try {
      const r = await fetch(`${API_URL}/ask`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, history }) });
      const body = await r.json();
      if (!r.ok) throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${r.status})`);
      setMsgs((m) => [...m, { role: "assistant", content: body.answer, tools: body.tool_calls, failed: !body.ok }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "assistant", content: `Sorry — ${(e as Error).message}`, failed: true }]);
    } finally { setBusy(false); }
  }

  const live = status === "ready";
  return (
    <>
      <PageHeader eyebrow="AI analyst" title="Ask the data in plain English">
        Ask a question about Germany's electricity demand and get an answer based only on this project's data.
      </PageHeader>

      <div>
        <ul className="mb-4 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-ink2">
          <li className="flex items-center gap-1.5"><Database size={15} className="text-brand" />Answers only from this data</li>
          <li className="flex items-center gap-1.5"><Eye size={15} className="text-brand" />Shows the data behind each answer</li>
          <li className="flex items-center gap-1.5"><ShieldCheck size={15} className="text-brand" />Read-only — nothing can be changed</li>
        </ul>

        <section className="card flex min-h-[560px] flex-col">
          <div className="flex items-center justify-between border-b border-line px-4 py-3">
            <div className="flex items-center gap-2 text-sm font-medium"><Bot size={17} className="text-brand" />GridSage Energy Analyst</div>
            <StatusBadge status={status} />
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto px-4 py-5">
            {msgs.length === 0 && (
              <div className="mx-auto max-w-4xl py-6 text-center">
                <div className="mx-auto mb-3 grid h-11 w-11 place-items-center rounded bg-brandsoft text-brand"><Sparkles size={20} /></div>
                <div className="text-[16px] font-semibold tracking-tight">{live ? "What would you like to know?" : "The analyst is not connected here"}</div>
                <p className="mt-1.5 text-[13px] leading-relaxed text-ink2">{notice(status)}</p>
                <div className="mt-6 grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  {EXAMPLES.map((q) => (
                    <button key={q} disabled={!live} onClick={() => ask(q)}
                      className="rounded border border-line bg-surface px-4 py-3 text-left text-[14px] text-ink2 transition-colors enabled:hover:border-brand/60 enabled:hover:text-ink disabled:opacity-60">{q}</button>
                  ))}
                </div>
              </div>
            )}
            {msgs.map((m, i) => <Bubble key={i} m={m} />)}
            {busy && <div className="flex items-center gap-2 text-[13px] text-muted"><Loader2 size={15} className="animate-spin" />Looking up the data…</div>}
            <div ref={endRef} />
          </div>

          <form className="border-t border-line p-3" onSubmit={(e) => { e.preventDefault(); ask(input); }}>
            <div className="flex items-end gap-2 rounded border border-line bg-sunken px-3 py-2 focus-within:ring-2 focus-within:ring-brand/40">
              <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={1} maxLength={1000} disabled={!live || busy}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(input); } }}
                placeholder={live ? "Ask about demand, wind and solar, prices, forecasts or anomalies…" : "Not available"}
                className="max-h-32 flex-1 resize-none bg-transparent py-1 text-sm text-ink placeholder:text-muted focus:outline-none disabled:cursor-not-allowed" aria-label="Question" />
              <button type="submit" disabled={!live || busy || !input.trim()} className="btn-primary px-2.5 py-2" aria-label="Send"><ArrowUp size={16} /></button>
            </div>
            <p className="mt-2 px-1 text-[11px] text-muted">Answers can contain mistakes — check the data used.</p>
          </form>
        </section>
      </div>
    </>
  );
}

function notice(s: Status) {
  switch (s) {
    case "ready": return "Try one of these, or type your own question.";
    case "checking": return "Waking up the analyst. This can take up to a minute after a quiet spell.";
    case "no-key": return "The AI analyst is not configured yet.";
    case "offline": return "The AI analyst is offline right now.";
    default: return "Here are examples of what you can ask.";
  }
}

function StatusBadge({ status }: { status: Status }) {
  const map: Record<Status, [string, string]> = {
    ready: ["Online", "var(--c3)"], checking: ["Connecting", "var(--c4)"], "no-key": ["Not configured", "var(--c4)"],
    offline: ["Offline", "var(--cmuted)"], "not-deployed": ["Not connected", "var(--cmuted)"],
  };
  const [label, color] = map[status];
  return <span className="chip"><span className="h-2 w-2 rounded-full" style={{ background: color }} />{label}</span>;
}

function Bubble({ m }: { m: Msg }) {
  const user = m.role === "user";
  return (
    <div className={clsx("flex gap-3", user && "flex-row-reverse")}>
      <div className={clsx("grid h-8 w-8 shrink-0 place-items-center rounded-full", user ? "bg-sunken text-ink2" : "bg-brandsoft text-brand")}>
        {user ? <User size={15} /> : <Bot size={15} />}
      </div>
      <div className={clsx("max-w-[85%] rounded-md px-4 py-2.5 text-sm leading-relaxed",
        user ? "bg-brand text-onbrand" : m.failed ? "border border-line bg-sunken text-ink2" : "border border-line bg-surface text-ink")}>
        <div className="whitespace-pre-wrap">{m.content}</div>
        {m.tools && m.tools.length > 0 && (
          <details className="mt-2 text-xs text-ink2">
            <summary className="cursor-pointer select-none text-muted">Data used ({m.tools.length} lookup{m.tools.length > 1 ? "s" : ""})</summary>
            <ul className="mt-1.5 space-y-1">
              {m.tools.map((t, i) => {
                const args = Object.values(t.arguments).filter((v) => v !== null && v !== false && v !== true);
                return (
                  <li key={i} className="tnum">
                    <b className="font-medium">{TOOL_LABELS[t.name] ?? t.name}</b>{args.length > 0 && <> · {args.join(" – ")}</>}
                    {t.error && <span className="text-[color:var(--c2)]"> — not available</span>}
                  </li>
                );
              })}
            </ul>
          </details>
        )}
      </div>
    </div>
  );
}
