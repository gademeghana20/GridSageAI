import { Suspense } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { LogIn, LogOut, Moon, Sun, Zap } from "lucide-react";
import clsx from "clsx";
import { useTheme } from "../lib/theme";
import { Loading } from "./ui";
import { authConfigured, DEMO_EMAIL, useAuth } from "../lib/auth";

const NAV = [
  { to: "/overview", label: "Overview" },
  { to: "/patterns", label: "Patterns" },
  { to: "/forecasting", label: "Forecasting" },
  { to: "/anomalies", label: "Anomalies" },
  { to: "/analyst", label: "AI Analyst" },
  { to: "/about", label: "About" },
];

export function Logo({ size = "md" }: { size?: "md" | "lg" }) {
  const lg = size === "lg";
  return (
    <span className="flex items-center gap-2.5">
      <span className={clsx("relative grid place-items-center rounded border border-brand/60 text-brand", lg ? "h-11 w-11" : "h-8 w-8")}
        style={{ boxShadow: "0 0 18px rgb(var(--glow) / 0.35), inset 0 0 12px rgb(var(--glow) / 0.15)" }}>
        <Zap size={lg ? 22 : 17} strokeWidth={2.4} />
      </span>
      <span className={clsx("font-semibold tracking-tight", lg ? "text-[26px]" : "text-[18px]")}>
        GRID<span className="text-brand">SAGE</span>
      </span>
    </span>
  );
}

export function ThemeIconButton() {
  const { theme, toggle } = useTheme();
  return (
    <button onClick={toggle} className="grid h-9 w-9 place-items-center rounded border border-line text-ink2 transition-colors hover:border-brand/60 hover:text-ink"
      aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} title={theme === "dark" ? "Light mode" : "Dark mode"}>
      {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}

function UserArea() {
  const { session, signOut } = useAuth();
  const navigate = useNavigate();
  const email = session?.user.email;
  if (!authConfigured || !email) {
    return (
      <Link to="/" className="grid h-9 w-9 place-items-center rounded border border-line text-ink2 hover:border-brand/60 hover:text-ink" title="Sign in" aria-label="Sign in">
        <LogIn size={16} />
      </Link>
    );
  }
  const isDemo = !!DEMO_EMAIL && email.toLowerCase() === DEMO_EMAIL.toLowerCase();
  return (
    <>
      <span className="hidden items-center gap-2 rounded border border-line px-3 py-1.5 sm:flex" title={email}>
        <span className="glow-dot" />
        <span className="max-w-[180px] truncate font-mono text-[12px] text-ink2">{isDemo ? "DEMO ACCOUNT" : email}</span>
      </span>
      <button onClick={async () => { await signOut(); navigate("/", { replace: true }); }}
        className="grid h-9 w-9 place-items-center rounded border border-line text-ink2 hover:border-brand/60 hover:text-ink" title="Sign out" aria-label="Sign out">
        <LogOut size={16} />
      </button>
    </>
  );
}

export default function Layout() {
  const { pathname } = useLocation();
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-line bg-page/85 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1320px] items-center gap-6 px-4 sm:px-6 lg:px-8">
          <Link to="/overview" className="shrink-0"><Logo /></Link>
          <nav className="hidden h-full items-stretch gap-1 md:flex" aria-label="Main">
            {NAV.map(({ to, label }) => (
              <NavLink key={to} to={to}
                className={({ isActive }) => clsx("relative flex items-center px-3 text-[14px] font-medium transition-colors",
                  isActive ? "text-ink" : "text-muted hover:text-ink")}>
                {({ isActive }) => (<>
                  {label}
                  {isActive && <span className="absolute inset-x-2 -bottom-px h-[2px] bg-brand" style={{ boxShadow: "0 0 10px rgb(var(--glow) / 0.9)" }} />}
                </>)}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <span className="hidden items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-muted lg:flex">
              <span className="glow-dot" style={{ animation: "gs-pulse 2.4s ease-in-out infinite" }} />DE grid · 2015–2020
            </span>
            <ThemeIconButton />
            <UserArea />
          </div>
        </div>
        {/* mobile tabs */}
        <nav className="flex gap-1 overflow-x-auto border-t border-line px-3 md:hidden" aria-label="Main">
          {NAV.map(({ to, label }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) => clsx("relative shrink-0 px-3 py-2.5 text-[13px] font-medium", isActive ? "text-ink" : "text-muted")}>
              {({ isActive }) => (<>
                {label}
                {isActive && <span className="absolute inset-x-2 bottom-0 h-[2px] bg-brand" style={{ boxShadow: "0 0 10px rgb(var(--glow) / 0.9)" }} />}
              </>)}
            </NavLink>
          ))}
        </nav>
      </header>

      <main key={pathname} className="mx-auto w-full max-w-[1320px] px-4 pb-12 pt-8 sm:px-6 lg:px-8">
        <Suspense fallback={<Loading />}><Outlet /></Suspense>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-2 px-4 py-4 font-mono text-[11px] text-muted sm:px-6 lg:px-8">
          <span>Data: ENTSO-E Transparency Platform via{" "}
            <a className="underline underline-offset-2 hover:text-ink" href="https://doi.org/10.25832/time_series/2020-10-06" target="_blank" rel="noreferrer">Open Power System Data</a>.
            Not endorsed by ENTSO-E or OPSD.</span>
          <span>GridSage AI</span>
        </div>
      </footer>
    </div>
  );
}
