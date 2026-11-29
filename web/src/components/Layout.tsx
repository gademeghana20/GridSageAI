import { Suspense, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Activity, BarChart3, Bot, Info, LayoutDashboard, LogIn, LogOut, Menu, Moon, Sparkles, Sun, TriangleAlert, X, Zap } from "lucide-react";
import clsx from "clsx";
import { useTheme } from "../lib/theme";
import { Loading } from "./ui";
import { authConfigured, DEMO_EMAIL, useAuth } from "../lib/auth";

const NAV = [
  { to: "/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/patterns", label: "Demand patterns", icon: BarChart3 },
  { to: "/forecasting", label: "Forecasting", icon: Activity },
  { to: "/anomalies", label: "Anomalies", icon: TriangleAlert },
  { to: "/analyst", label: "AI Analyst", icon: Bot },
];
const NAV2 = [{ to: "/about", label: "About", icon: Info }];

function Brand() {
  return (
    <Link to="/overview" className="flex items-center gap-2.5">
      <div className="relative grid h-9 w-9 place-items-center rounded-xl bg-white/20 text-white">
        <Zap size={19} strokeWidth={2.6} />
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-[#fc9272] ring-2 ring-sidebar" />
      </div>
      <span className="text-[21px] font-medium tracking-tight text-white">GridSage<span className="font-light opacity-90">AI</span></span>
    </Link>
  );
}

function NavItems({ items, onNavigate }: { items: typeof NAV; onNavigate?: () => void }) {
  return (
    <>
      {items.map(({ to, label, icon: Icon }) => (
        <NavLink key={to} to={to} onClick={onNavigate}
          className={({ isActive }) => clsx(
            "flex items-center gap-3 rounded-xl px-4 py-2.5 text-[14px] font-medium text-white transition-colors",
            isActive ? "bg-sidebaractive" : "hover:bg-white/10")}>
          {({ isActive }) => (<>
            <Icon size={19} strokeWidth={2} />
            <span className="flex-1">{label}</span>
            {isActive && <span className="h-1.5 w-1.5 rounded-full bg-white" />}
          </>)}
        </NavLink>
      ))}
    </>
  );
}

function SidebarBody({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <>
      <Link to="/analyst" onClick={onNavigate}
        className="flex items-center justify-center gap-2 rounded-full bg-white px-4 py-2.5 text-sm font-medium text-[#a50f15] shadow-sm transition-opacity hover:opacity-95">
        <Sparkles size={16} /> Ask the AI analyst
      </Link>
      <nav className="flex flex-col gap-1" aria-label="Main"><NavItems items={NAV} onNavigate={onNavigate} /></nav>
      <nav className="flex flex-col gap-1 border-t border-white/15 pt-4" aria-label="About"><NavItems items={NAV2} onNavigate={onNavigate} /></nav>
      <SignOutButton onNavigate={onNavigate} />
      <p className="text-[11px] leading-relaxed text-white/70">
        Data: ENTSO-E Transparency Platform via{" "}
        <a className="underline underline-offset-2 hover:text-white" href="https://doi.org/10.25832/time_series/2020-10-06" target="_blank" rel="noreferrer">Open Power System Data</a>.
        Not endorsed by ENTSO-E or OPSD.
      </p>
    </>
  );
}

function SignOutButton({ onNavigate }: { onNavigate?: () => void }) {
  const { session, signOut } = useAuth();
  const navigate = useNavigate();
  const cls = "mt-auto flex items-center justify-center gap-2 rounded-full border border-white/50 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-white/10";
  if (!authConfigured || !session) {
    return <Link to="/" onClick={onNavigate} className={cls}><LogIn size={16} /> Sign in</Link>;
  }
  return (
    <button className={cls} onClick={async () => { onNavigate?.(); await signOut(); navigate("/", { replace: true }); }}>
      <LogOut size={16} /> Sign out
    </button>
  );
}

function UserChip() {
  const { session } = useAuth();
  const email = session?.user.email;
  if (!email) {
    return (
      <span className="hidden items-center gap-2 rounded-full bg-brand py-1.5 pl-1.5 pr-4 text-white sm:flex">
        <span className="grid h-7 w-7 place-items-center rounded-full bg-white/20 text-[11px] font-bold">DE</span>
        <span className="leading-tight"><span className="block text-[13px] font-medium">Germany · national grid</span>
          <span className="block text-[11px] opacity-80">Historical data 2015 – Sep 2020</span></span>
      </span>
    );
  }
  const isDemo = !!DEMO_EMAIL && email.toLowerCase() === DEMO_EMAIL.toLowerCase();
  return (
    <span className="hidden items-center gap-2 rounded-full bg-brand py-1.5 pl-1.5 pr-4 text-white sm:flex" title={email}>
      <span className="grid h-7 w-7 place-items-center rounded-full bg-white/20 text-[11px] font-bold">{email.slice(0, 2).toUpperCase()}</span>
      <span className="leading-tight"><span className="block max-w-[200px] truncate text-[13px] font-medium">{email}</span>
        <span className="block text-[11px] opacity-80">{isDemo ? "Demo account" : "Signed in"}</span></span>
    </span>
  );
}

export function ThemeIconButton() {
  const { theme, toggle } = useTheme();
  return (
    <button onClick={toggle} className="grid h-10 w-10 place-items-center rounded-full text-ink2 transition-colors hover:bg-sunken"
      aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} title={theme === "dark" ? "Light mode" : "Dark mode"}>
      {theme === "dark" ? <Sun size={19} /> : <Moon size={19} />}
    </button>
  );
}

export default function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  return (
    <div className="min-h-full lg:grid lg:grid-cols-[260px_1fr]">
      <aside className="sticky top-0 hidden h-screen flex-col gap-5 overflow-y-auto bg-sidebar px-4 py-5 lg:flex">
        <div className="px-2"><Brand /></div>
        <SidebarBody />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <div className="absolute left-0 top-0 flex h-full w-72 flex-col gap-5 overflow-y-auto bg-sidebar p-5 shadow-xl">
            <div className="flex items-center justify-between"><Brand />
              <button className="grid h-9 w-9 place-items-center rounded-full text-white hover:bg-white/10" onClick={() => setOpen(false)} aria-label="Close menu"><X size={19} /></button></div>
            <SidebarBody onNavigate={() => setOpen(false)} />
          </div>
        </div>
      )}

      <div className="min-w-0">
        <header className="sticky top-0 z-30 flex items-center gap-2 border-b border-line bg-page/90 px-4 py-3 backdrop-blur sm:px-6 lg:border-0 lg:bg-transparent lg:px-10 lg:backdrop-blur-0">
          <button className="grid h-10 w-10 place-items-center rounded-full text-ink2 hover:bg-sunken lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <span className="text-[17px] font-medium lg:hidden">GridSage AI</span>
          <div className="ml-auto flex items-center gap-2">
            <ThemeIconButton />
            <UserChip />
          </div>
        </header>
        <main key={pathname} className="mx-auto w-full max-w-[1280px] px-4 pb-10 pt-2 sm:px-6 lg:px-10">
          <Suspense fallback={<Loading />}><Outlet /></Suspense>
        </main>
      </div>
    </div>
  );
}
