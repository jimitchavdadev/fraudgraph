import { expect, test } from "@playwright/test";

test("analyst investigates fraud ring subgraph, scores new transfer, and confirms fraud", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "LEAD", exact: true }).click();

  await expect(page.getByText("Demo Ring Dataset Active")).toBeVisible();
  await expect(page.getByText("Explainable Alert Drivers")).toBeVisible();
  await expect(page.getByRole("img", { name: /Entity relationship graph/i })).toBeVisible();

  await page.getByLabel("Amount").fill("9100");
  await page.getByRole("button", { name: "Score", exact: true }).click();
  await expect(page.getByText(/Scored/i)).toBeVisible();

  await page.getByLabel("Analyst investigation notes").fill("E2E verified shared ring device");
  await page.getByRole("button", { name: "Confirm Fraud" }).click();
  await expect(page.getByText(/Recorded CONFIRMED_FRAUD/i)).toBeVisible();
});
