import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

type Theme = "light" | "dark";
const Ctx = createContext<{ theme: Theme; toggle: () => void }>({ theme: "light", toggle: () => {} });

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => (document.documentElement.dataset.theme === "dark" ? "dark" : "light"));
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("gs-theme", theme); } catch { /* storage may be unavailable */ }
  }, [theme]);
  const toggle = () => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next; // set before re-render so chart colours read the new tokens
    setTheme(next);
  };
  return <Ctx.Provider value={{ theme, toggle }}>{children}</Ctx.Provider>;
}
export const useTheme = () => useContext(Ctx);

/** Resolved chart colours for the current theme (Recharts needs concrete values, not CSS vars in every prop). */
export function useChartColors() {
  const { theme } = useTheme();
  const [c, setC] = useState(read);
  useEffect(() => setC(read()), [theme]);
  return c;
}
function read() {
  const s = getComputedStyle(document.documentElement);
  const v = (n: string) => s.getPropertyValue(n).trim();
  return {
    c1: v("--c1"), c2: v("--c2"), c3: v("--c3"), c4: v("--c4"), muted: v("--cmuted"), ink: v("--cink"),
    grid: v("--grid"), axis: v("--axis"),
    seq: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => v(`--seq${i}`)),
  };
}
