import { defineConfig, devices } from "@playwright/test";

// Browser tests: build the real site, serve it, and drive it like a person.
// Locally you can use the installed Microsoft Edge instead of downloading a browser: E2E_BROWSER=msedge
const channel = process.env.E2E_BROWSER || undefined;

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://127.0.0.1:4173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], channel, viewport: { width: 1440, height: 900 } } },
    { name: "phone", use: { ...devices["Pixel 7"], channel }, testMatch: /mobile\.spec\.ts/ },
  ],
  webServer: {
    command: "npm run build && npx vite preview --port 4173 --strictPort --host 127.0.0.1",
    url: "http://127.0.0.1:4173",
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
    // Tests never touch the real Supabase project: an empty URL/key builds the site with sign-in switched off,
    // where "Use demo account" opens the dashboard directly. (Vite gives these real environment variables
    // priority over web/.env.) Real sign-in is checked separately against the live site.
    env: { VITE_SUPABASE_URL: "", VITE_SUPABASE_ANON_KEY: "", VITE_DEMO_EMAIL: "", VITE_DEMO_PASSWORD: "", VITE_API_URL: "" },
  },
});
