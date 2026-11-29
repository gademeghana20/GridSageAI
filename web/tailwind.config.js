/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: ["class", '[data-theme="dark"]'],
  theme: {
    extend: {
      fontFamily: { sans: ["Space Grotesk", "system-ui", "-apple-system", "Segoe UI", "sans-serif"], mono: ["IBM Plex Mono", "ui-monospace", "Consolas", "monospace"] },
      colors: {
        page: "rgb(var(--page) / <alpha-value>)",
        surface: "rgb(var(--surface) / <alpha-value>)",
        sunken: "rgb(var(--sunken) / <alpha-value>)",
        line: "rgb(var(--line) / <alpha-value>)",
        ink: "rgb(var(--ink) / <alpha-value>)",
        ink2: "rgb(var(--ink2) / <alpha-value>)",
        muted: "rgb(var(--muted) / <alpha-value>)",
        brand: "rgb(var(--brand) / <alpha-value>)",
        brandsoft: "rgb(var(--brandsoft) / <alpha-value>)",
        onbrand: "rgb(var(--onbrand) / <alpha-value>)",
        sidebar: "rgb(var(--sidebar) / <alpha-value>)",
        sidebaractive: "rgb(var(--sidebar-active) / <alpha-value>)",
      },
      boxShadow: { card: "0 1px 2px rgb(0 0 0 / 0.04), 0 1px 3px rgb(0 0 0 / 0.06)" },
    },
  },
  plugins: [],
};
