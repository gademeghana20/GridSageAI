import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { enterWithDemo, PAGES, watchErrors } from "./helpers";

test("sign-in page shows the form and the demo option", async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in to GridSage" })).toBeVisible();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByLabel("Password", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /use demo account/i })).toBeEnabled();
  expect(errors).toEqual([]);
});

test("demo account opens the dashboard, and every page loads with its charts", async ({ page }) => {
  const errors = watchErrors(page);
  await enterWithDemo(page);
  const nav = page.getByRole("navigation", { name: "Main" }).first();
  for (const p of PAGES) {
    await nav.getByRole("link", { name: p.tab, exact: true }).click();
    await expect(page).toHaveURL(new RegExp(`${p.path}$`));
    await expect(page.getByRole("heading", { level: 1, name: p.title })).toBeVisible();
    if (p.minCharts) {
      await expect.poll(() => page.locator("svg.recharts-surface").count(), { message: `charts on ${p.path}` })
        .toBeGreaterThanOrEqual(p.minCharts);
    }
  }
  expect(errors).toEqual([]);
});

test("headline numbers match the verified results", async ({ page }) => {
  await enterWithDemo(page);
  await expect(page.getByText("490", { exact: true }).first()).toBeVisible();     // TWh used in 2019
  await expect(page.getByText("2.34", { exact: true }).first()).toBeVisible();    // 2019 forecast MAPE
  await page.goto("/anomalies");
  await expect(page.getByText("353", { exact: true }).first()).toBeVisible();     // flagged hours
});

test("chart table view and year filter work", async ({ page }) => {
  await enterWithDemo(page);
  const card = page.locator("section").filter({ has: page.getByRole("heading", { name: "Daily electricity demand" }) });
  await card.getByRole("button", { name: "Table" }).click();
  await expect(card.getByRole("columnheader", { name: "Avg GW" })).toBeVisible();
  await card.getByRole("button", { name: "Chart" }).click();
  await page.getByRole("radio", { name: "2019" }).click();
  await expect(page.getByRole("radio", { name: "2019" })).toHaveAttribute("aria-checked", "true");
});

test("forecast week picker and anomaly event selection work", async ({ page }) => {
  const errors = watchErrors(page);
  await enterWithDemo(page);
  await page.goto("/forecasting");
  await page.getByRole("radio", { name: /2020/ }).click();
  await page.getByLabel("Week starting").selectOption("2020-04-06");
  await page.getByRole("button", { name: "Same hour last week" }).click();
  await page.goto("/anomalies");
  await page.getByRole("button", { name: /Thu, 20 Jun 2019/ }).first().click();
  await expect(page.getByRole("heading", { name: /Event detail · Thu, 20 Jun 2019/ })).toBeVisible();
  expect(errors).toEqual([]);
});

test("theme toggle switches between dark and light", async ({ page }) => {
  await enterWithDemo(page);
  const html = page.locator("html");
  const before = await html.getAttribute("data-theme");
  await page.getByRole("button", { name: /switch to (light|dark) mode/i }).click();
  await expect(html).not.toHaveAttribute("data-theme", before ?? "");
});

test("unknown address shows a page-not-found screen", async ({ page }) => {
  await enterWithDemo(page);
  await page.goto("/this-page-does-not-exist");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});

test.describe("accessibility in light mode (WCAG 2.1 A and AA)", () => {
  for (const p of [{ path: "/", name: "sign-in" }, { path: "/overview", name: "Overview" }, { path: "/forecasting", name: "Forecasting" }, { path: "/anomalies", name: "Anomalies" }]) {
    test(`no accessibility violations (light): ${p.name}`, async ({ page }) => {
      await page.addInitScript(() => localStorage.setItem("gs-theme", "light"));
      if (p.path !== "/") await enterWithDemo(page);
      await page.goto(p.path);
      await page.waitForLoadState("networkidle");
      await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length} element(s) - ${v.help}`);
      expect(summary, summary.join("\n")).toEqual([]);
    });
  }
});

test.describe("accessibility (WCAG 2.1 A and AA)", () => {
  for (const p of [{ path: "/", name: "sign-in" }, ...PAGES.map((x) => ({ path: x.path, name: x.tab }))]) {
    test(`no accessibility violations: ${p.name}`, async ({ page }) => {
      if (p.path !== "/") await enterWithDemo(page);
      await page.goto(p.path);
      await page.waitForLoadState("networkidle");
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length} element(s) - ${v.help}`);
      expect(summary, summary.join("\n")).toEqual([]);
    });
  }
});
