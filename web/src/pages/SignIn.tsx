import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Activity, BarChart3, Bot, Eye, EyeOff, Loader2, ShieldCheck, TriangleAlert, Zap } from "lucide-react";
import { ThemeIconButton } from "../components/Layout";
import { authConfigured, demoAvailable, useAuth } from "../lib/auth";

const FEATURES = [
  { icon: BarChart3, t: "Patterns at a glance", d: "Daily, weekly and seasonal demand cycles." },
  { icon: Activity, t: "Day-ahead forecasts", d: "Compared with the official ENTSO-E forecast." },
  { icon: TriangleAlert, t: "Anomalies explained", d: "Unusual hours matched to holidays and events." },
  { icon: Bot, t: "AI analyst", d: "Ask questions in plain English." },
  { icon: ShieldCheck, t: "Verified numbers", d: "Every figure checked against the source data." },
];

function Field({ label, type, value, onChange, autoComplete, right }: {
  label: string; type: string; value: string; onChange: (v: string) => void; autoComplete: string; right?: React.ReactNode;
}) {
  return (
    <label className="relative block">
      <span className="absolute -top-2 left-3 bg-surface px-1 text-xs text-ink2">{label}*</span>
      <input type={type} value={value} onChange={(e) => onChange(e.target.value)} required autoComplete={autoComplete}
        className="w-full rounded-lg border border-ink2/40 bg-transparent px-4 py-3.5 text-[15px] text-ink outline-none transition-colors focus:border-brand focus:ring-1 focus:ring-brand" />
      {right && <span className="absolute right-2 top-1/2 -translate-y-1/2">{right}</span>}
    </label>
  );
}

export default function SignIn() {
  const { session, signIn, signInDemo } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from || "/overview";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (session) return <Navigate to={from} replace />;

  async function run(kind: "form" | "demo", e?: FormEvent) {
    e?.preventDefault();
    setBusy(kind);
    setError(null);
    const err = kind === "demo" ? await signInDemo() : await signIn(email, password);
    setBusy(null);
    if (err) setError(err);
    else navigate(from, { replace: true });
  }

  return (
    <div className="min-h-full lg:grid lg:min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <section className="relative overflow-hidden bg-gradient-to-br from-[#cb181d] via-[#a50f15] to-[#67000d] px-6 py-10 text-white sm:px-12 lg:flex lg:flex-col lg:py-14">
        <div className="pointer-events-none absolute -right-24 -top-28 h-96 w-96 rounded-full bg-white/10" />
        <div className="pointer-events-none absolute -bottom-40 -left-24 h-[28rem] w-[28rem] rounded-full bg-white/[0.06]" />
        <div className="relative flex items-center gap-3">
          <div className="relative grid h-14 w-14 place-items-center rounded-2xl bg-white/20">
            <Zap size={28} strokeWidth={2.6} />
            <span className="absolute -right-1 -top-1 h-3.5 w-3.5 rounded-full bg-[#fc9272] ring-2 ring-[#b3121a]" />
          </div>
          <span className="text-[34px] font-medium tracking-tight">GridSage<span className="font-light opacity-90">AI</span></span>
        </div>
        <div className="relative mt-10 lg:mt-auto">
          <h1 className="text-[34px] font-bold leading-[1.08] tracking-tight sm:text-[44px]">From raw grid data<br />to clear decisions.</h1>
          <p className="mt-4 max-w-md text-[16px] leading-relaxed text-white/85">
            Energy demand intelligence for Germany's power grid — six years of hourly data, made easy to explore.
          </p>
          <ul className="mt-8 hidden space-y-4 lg:block">
            {FEATURES.map(({ icon: Icon, t, d }) => (
              <li key={t} className="flex items-start gap-3">
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white/15"><Icon size={17} /></span>
                <span><span className="block text-[15px] font-medium">{t}</span><span className="block text-[13px] text-white/80">{d}</span></span>
              </li>
            ))}
          </ul>
        </div>
        <div className="relative hidden lg:mt-auto lg:block" />
      </section>

      <section className="relative flex items-center justify-center bg-page px-6 py-12 sm:px-12">
        <div className="absolute right-4 top-4"><ThemeIconButton /></div>
        <div className="card w-full max-w-md p-8 shadow-[0_8px_30px_rgb(0_0_0/0.06)]">
          <h2 className="text-[26px] font-normal tracking-tight">Welcome back</h2>

          {!authConfigured && (
            <div className="mt-4 rounded-xl border border-line bg-sunken px-4 py-3 text-[13px] leading-relaxed text-ink2">
              Sign-in is not set up yet.{" "}
              <Link to="/overview" className="link">Continue to the dashboard</Link>
            </div>
          )}

          <form className="mt-6 space-y-5" onSubmit={(e) => run("form", e)}>
            <Field label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" />
            <Field label="Password" type={show ? "text" : "password"} value={password} onChange={setPassword} autoComplete="current-password"
              right={<button type="button" onClick={() => setShow((v) => !v)} aria-label={show ? "Hide password" : "Show password"}
                className="grid h-9 w-9 place-items-center rounded-full text-muted hover:bg-sunken">{show ? <EyeOff size={17} /> : <Eye size={17} />}</button>} />
            {error && <p role="alert" className="text-[13px] text-brand">{error}</p>}
            <button type="submit" disabled={!authConfigured || busy !== null} className="btn-primary w-full py-3 text-[15px]">
              {busy === "form" && <Loader2 size={16} className="animate-spin" />}Sign in
            </button>
          </form>

          {(demoAvailable || !authConfigured) && (
            <>
              <div className="my-6 h-px bg-line" />
              <p className="text-center text-[14px] text-ink2">Just looking?</p>
              <div className="mt-3 flex justify-center">
                <button onClick={() => run("demo")} disabled={!demoAvailable || busy !== null}
                  className="inline-flex items-center gap-2 rounded-full border border-ink2/40 px-6 py-2 text-[14px] font-medium text-brand transition-colors hover:border-brand hover:bg-brandsoft/60 disabled:opacity-50">
                  {busy === "demo" && <Loader2 size={15} className="animate-spin" />}Try the demo account
                </button>
              </div>
            </>
          )}

          <p className="mt-8 text-center text-[11px] leading-relaxed text-muted">
            Data: ENTSO-E Transparency Platform via Open Power System Data. Not endorsed by ENTSO-E or OPSD.
          </p>
        </div>
      </section>
    </div>
  );
}
