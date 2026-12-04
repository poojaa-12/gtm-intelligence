import { expect, test } from "@playwright/test";

test("executive sees MRR, a prior-month delta, and freshness", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Monthly recurring revenue")).toBeVisible();
  await expect(page.getByTestId("data-as-of")).toContainText("Metrics validated against warehouse models");
  await expect(page.getByText("vs prior month")).toBeVisible();
});

test("sales manager filters the enterprise funnel and opens lists", async ({ page }) => {
  await page.goto("/funnel");
  await page.getByTestId("funnel-segment").selectOption("enterprise");
  await expect(page.getByText("Opportunity drilldown")).toBeVisible();
  await page.goto("/lists");
  await page.getByRole("button", { name: "At-risk renewals" }).click();
  await expect(page.getByTestId("export-csv")).toBeVisible();
});

test("customer success reviews a renewal account owner", async ({ page }) => {
  await page.goto("/health");
  await expect(page.getByTestId("health-owner").first()).toBeVisible();
  await page.locator("tbody a").first().click();
  await expect(page.getByTestId("account-owner")).toContainText("Owner");
});

test("revenue operations sees reconciliation against the ledger", async ({ page }) => {
  await page.goto("/quality");
  await expect(page.getByTestId("reconciliation")).toBeVisible();
  await expect(page.getByText("trustworthy yes")).toBeVisible();
});
