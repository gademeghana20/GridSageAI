import { expect, type Page } from "@playwright/test";

/** Collect uncaught page errors and console errors so every test can assert there were none. */
export function watchErrors(page: Page) {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") errors.push(`console: ${m.text()}`); });
  return errors;
}

/** Sign in the way a visitor would: the "Use demo account" button.
 *  With Supabase configured this signs in to the demo account; without it, it opens the dashboard directly. */
export async function enterWithDemo(page: Page) {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in to GridSage" })).toBeVisible();
  await page.getByRole("button", { name: /use demo account/i }).click();
  await expect(page).toHaveURL(/\/overview$/);
  await expect(page.getByRole("heading", { level: 1, name: "Energy demand intelligence" })).toBeVisible();
}

export const PAGES = [
  { tab: "Overview", path: "/overview", title: "Energy demand intelligence", minCharts: 5 },
  { tab: "Patterns", path: "/patterns", title: "When does Germany use electricity?", minCharts: 4 },
  { tab: "Forecasting", path: "/forecasting", title: "Predicting tomorrow's demand, hour by hour", minCharts: 3 },
  { tab: "Anomalies", path: "/anomalies", title: "Which hours and days were unusual?", minCharts: 2 },
  { tab: "AI Analyst", path: "/analyst", title: "Ask the data in plain English", minCharts: 0 },
  { tab: "About", path: "/about", title: "About this project", minCharts: 0 },
];
