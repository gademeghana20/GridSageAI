import { Link } from "react-router-dom";
import { Activity, ArrowRight, BarChart3, Bot, ShieldCheck, TriangleAlert, Zap } from "lucide-react";
import { ThemeIconButton } from "../components/Layout";

const FEATURES = [
  { icon: BarChart3, t: "Patterns at a glance", d: "Daily, weekly and seasonal demand cycles." },
  { icon: Activity, t: "Day-ahead forecasts", d: "Compared with the official ENTSO-E forecast." },
  { icon: TriangleAlert, t: "Anomalies explained", d: "Unusual hours matched to holidays and events." },
  { icon: Bot, t: "AI analyst", d: "Ask questions in plain English." },
  { icon: ShieldCheck, t: "Verified numbers", d: "Every figure checked against the source data." },
];

const SHORTCUTS = [
  { to: "/forecasting", label: "Forecasts" },
  { to: "/anomalies", label: "Anomalies" },
  { to: "/analyst", label: "AI Analyst" },
];

export default function Welcome() {
  return (
    <div className="min-h-full lg:grid lg:min-h-screen lg:grid-cols-[1.05fr_1fr]">
      {/* Brand panel */}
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

      {/* Welcome card */}
      <section className="relative flex items-center justify-center bg-page px-6 py-12 sm:px-12">
        <div className="absolute right-4 top-4"><ThemeIconButton /></div>
        <div className="card w-full max-w-md p-8 shadow-[0_8px_30px_rgb(0_0_0/0.06)]">
          <h2 className="text-[26px] font-normal tracking-tight">Welcome</h2>
          <p className="mt-2 text-[15px] leading-relaxed text-ink2">
            Explore how Germany uses electricity — demand patterns, forecasts and unusual events from 2015 to 2020.
          </p>

          <Link to="/overview" className="btn-primary mt-7 w-full py-3 text-[15px]">
            Explore the dashboard <ArrowRight size={17} />
          </Link>

          <div className="my-7 h-px bg-line" />

          <p className="text-center text-[14px] text-ink2">Or jump straight to:</p>
          <div className="mt-3 flex flex-wrap justify-center gap-2">
            {SHORTCUTS.map((s) => (
              <Link key={s.to} to={s.to}
                className="rounded-full border border-ink2/40 px-5 py-2 text-[14px] font-medium text-brand transition-colors hover:border-brand hover:bg-brandsoft/60">
                {s.label}
              </Link>
            ))}
          </div>

          <p className="mt-8 text-center text-[11px] leading-relaxed text-muted">
            Data: ENTSO-E Transparency Platform via Open Power System Data. Not endorsed by ENTSO-E or OPSD.
          </p>
        </div>
      </section>
    </div>
  );
}
