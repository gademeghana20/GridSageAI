import { expect, test } from "@playwright/test";
import { enterWithDemo, watchErrors } from "./helpers";

test("phone: sign-in fits the screen and the scrolling tabs navigate", async ({ page }) => {
  const errors = watchErrors(page);
  await enterWithDemo(page);
  // no horizontal page scroll on a phone
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  const tabs = page.getByRole("navigation", { name: "Main" }).last();
  await tabs.getByRole("link", { name: "Forecasting", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Predicting tomorrow's demand, hour by hour" })).toBeVisible();
  expect(errors).toEqual([]);
});
