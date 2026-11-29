import { useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Loader2 } from "lucide-react";
import { Logo, ThemeIconButton } from "../components/Layout";
import { authConfigured, demoAvailable, useAuth } from "../lib/auth";

/** Decorative animated "power grid": transmission lines with pulses flowing along them. */
function GridBackdrop() {
  const lines = [
    "M-50 180 L260 180 L360 280 L760 280 L860 180 L1500 180",
    "M-50 520 L180 520 L300 400 L640 400 L760 520 L1500 520",
    "M-50 720 L420 720 L520 620 L980 620 L1080 720 L1500 720",
    "M220 -50 L220 140 L360 280",
    "M1120 -50 L1120 180",
    "M980 620 L980 900",
    "M640 400 L640 -50",
  ];
  const nodes = [[260, 180], [360, 280], [760, 280], [860, 180], [300, 400], [640, 400], [760, 520], [520, 620], [980, 620], [1120, 180]];
  return (
    <svg className="pointer-events-none absolute inset-0 h-full w-full" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden>
      {lines.map((d, i) => (
        <g key={i}>
          <path d={d} fill="none" stroke="rgb(var(--glow) / 0.16)" strokeWidth="1.5" />
          <path d={d} fill="none" stroke="rgb(var(--glow) / 0.85)" strokeWidth="2" strokeLinecap="round"
            strokeDasharray="14 226" style={{ animation: `gs-flow ${5 + (i % 4)}s linear infinite`, animationDelay: `${i * -0.9}s`, filter: "drop-shadow(0 0 4px rgb(var(--glow)))" }} />
        </g>
      ))}
      {nodes.map(([x, y], i) => (
        <g key={i}>
          <circle cx={x} cy={y} r="9" fill="rgb(var(--glow) / 0.08)" />
          <circle cx={x} cy={y} r="3.5" fill="rgb(var(--glow) / 0.9)" style={{ animation: `gs-pulse ${2 + (i % 3)}s ease-in-out infinite` }} />
        </g>
      ))}
    </svg>
  );
}

function Field({ label, type, value, onChange, autoComplete, right }: {
  label: string; type: string; value: string; onChange: (v: string) => void; autoComplete: string; right?: ReactNode;
}) {
  return (
    <label className="block">
      <span className="panel-label">{label}</span>
      <span className="relative mt-1.5 block">
        <input type={type} value={value} onChange={(e) => onChange(e.target.value)} required autoComplete={autoComplete}
          className="w-full rounded border border-line bg-sunken px-3.5 py-3 text-[15px] text-ink outline-none transition-colors focus:border-brand focus:ring-1 focus:ring-brand" />
        {right && <span className="absolute right-1.5 top-1/2 -translate-y-1/2">{right}</span>}
      </span>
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
    // Without Supabase there is no account to sign in to: the demo button simply opens the dashboard.
    if (kind === "demo" && !authConfigured) { navigate(from, { replace: true }); return; }
    setBusy(kind);
    setError(null);
    const err = kind === "demo" ? await signInDemo() : await signIn(email, password);
    setBusy(null);
    if (err) setError(err);
    else navigate(from, { replace: true });
  }

  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden">
      <GridBackdrop />
      <div className="pointer-events-none absolute inset-0" style={{ background: "radial-gradient(ellipse at center, rgb(var(--page) / 0.1) 0%, rgb(var(--page) / 0.6) 75%)" }} />

      <header className="relative flex items-center justify-between px-5 py-4 sm:px-8">
        <Logo />
        <ThemeIconButton />
      </header>

      <main className="relative flex flex-1 items-center justify-center px-5 py-10">
        <div className="card w-full max-w-[420px] p-7 sm:p-8"
          style={{ boxShadow: "0 0 0 1px rgb(var(--glow) / 0.18), 0 20px 60px rgb(0 0 0 / 0.35), 0 0 60px rgb(var(--glow) / 0.08)" }}>
          <span className="pointer-events-none absolute left-0 top-0 h-[2px] w-full bg-brand" style={{ boxShadow: "0 0 12px rgb(var(--glow) / 0.9)" }} />
          <div className="panel-label flex items-center gap-2 text-brand"><span className="glow-dot" />Secure access</div>
          <h1 className="mt-3 text-[26px] font-semibold tracking-tight">Sign in to GridSage</h1>
          <p className="mt-1.5 text-[14px] text-ink2">Energy demand intelligence for Germany's power grid.</p>

          {!authConfigured && (
            <div className="mt-5 rounded border border-line bg-sunken px-4 py-3 text-[13px] leading-relaxed text-ink2">
              Sign-in is not set up yet.{" "}
              <Link to="/overview" className="link">Continue to the dashboard</Link>
            </div>
          )}

          <form className="mt-6 space-y-4" onSubmit={(e) => run("form", e)}>
            <Field label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" />
            <Field label="Password" type={show ? "text" : "password"} value={password} onChange={setPassword} autoComplete="current-password"
              right={<button type="button" onClick={() => setShow((v) => !v)} aria-label={show ? "Hide password" : "Show password"}
                className="grid h-9 w-9 place-items-center rounded text-muted hover:text-ink">{show ? <EyeOff size={17} /> : <Eye size={17} />}</button>} />
            {error && <p role="alert" className="text-[13px] text-brand">{error}</p>}
            <button type="submit" disabled={!authConfigured || busy !== null} className="btn-primary w-full py-3 text-[15px]">
              {busy === "form" && <Loader2 size={16} className="animate-spin" />}Sign in
            </button>
          </form>

          {(demoAvailable || !authConfigured) && (
            <div className="mt-6 flex items-center justify-between gap-3 border-t border-line pt-5">
              <span className="text-[14px] text-ink2">Just looking around?</span>
              <button onClick={() => run("demo")} disabled={(authConfigured && !demoAvailable) || busy !== null}
                className="btn shrink-0 font-mono text-[12px] uppercase tracking-wider disabled:opacity-50">
                {busy === "demo" && <Loader2 size={14} className="animate-spin" />}Use demo account
              </button>
            </div>
          )}
        </div>
      </main>

      <footer className="relative px-5 pb-5 text-center font-mono text-[11px] text-muted">
        Data: ENTSO-E Transparency Platform via Open Power System Data · Not endorsed by ENTSO-E or OPSD
      </footer>
    </div>
  );
}
