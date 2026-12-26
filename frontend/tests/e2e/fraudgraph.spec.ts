import { expect, test } from "@playwright/test";

test("full investigation workflow: auth, ingest, batch, graph, case triage, reload persistence, RBAC & viewports", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().includes("401") && !m.text().includes("422")) {
      errors.push(m.text());
    }
  });

  // 1. Invalid login shows error alert, then valid LEAD login succeeds
  await page.goto("/");
  await page.getByLabel("Email").fill("lead@fraudgraph.demo");
  await page.getByLabel("Password").fill("wrong-pass");
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page.getByRole("alert")).toContainText(/Invalid credentials/i);

  await page.getByRole("button", { name: "LEAD", exact: true }).click();
  await expect(page.getByText(/Demo Dataset/i)).toBeVisible();
  await expect(page.getByText("Explainable Alert Drivers")).toBeVisible();
  await expect(page.getByRole("img", { name: /Entity relationship graph/i })).toBeVisible();
  await page.screenshot({ path: "../test-results/e2e-desktop-1280.png", fullPage: true });

  // 2. Invalid amount client validation + valid single transaction ingest
  await page.getByLabel("Amount").fill("-5");
  await page.getByRole("button", { name: "Score", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText(/positive finite number/i);

  await page.getByLabel("Amount").fill("9100");
  await page.getByRole("button", { name: "Score", exact: true }).click();
  await expect(page.getByText(/Scored/i)).toBeVisible();

  // 3. Batch JSON ingest
  await page.getByRole("button", { name: /Batch JSON/i }).click();
  await page.getByLabel("Batch transactions JSON").fill(
    JSON.stringify([
      {
        external_tx_id: `FG-E2E-B-${Date.now()}`,
        source_account: "ACCT-E2E-1",
        target_account: "ACCT-E2E-2",
        device_id: "DEV-E2E-1",
        ip_address: "198.51.100.99",
        amount: 210,
      },
    ])
  );
  await page.getByRole("button", { name: "Submit Batch" }).click();
  await expect(page.getByText(/Batch ingested 1 transactions/i)).toBeVisible();

  // 4. Case triage (Investigate + Confirm Fraud) & reload persistence
  await page.getByLabel("Analyst investigation notes").fill("E2E verified shared ring device");
  await page.getByRole("button", { name: "Investigate" }).click();
  await expect(page.getByText(/INVESTIGATING/i).first()).toBeVisible();

  await page.getByRole("button", { name: "Confirm Fraud" }).click();
  await expect(page.getByText(/Recorded CONFIRMED_FRAUD/i)).toBeVisible();

  await page.reload();
  await expect(page.getByText(/CONFIRMED_FRAUD/).first()).toBeVisible();

  // 5. Transactions feed tab
  await page.getByRole("button", { name: /Transactions \(/i }).click();
  await expect(page.getByLabel("Minimum transaction score")).toBeVisible();

  // 6. Sign out & verify VIEWER RBAC hides ingest & verdict controls
  await page.getByRole("button", { name: "Sign Out" }).click();
  await page.getByRole("button", { name: "REVIEWER", exact: true }).click();
  await expect(page.getByText(/reviewer@fraudgraph\.demo \(VIEWER\)/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirm Fraud" })).toHaveCount(0);
  await expect(page.getByText("Ingest & Score Transaction")).toHaveCount(0);

  // 7. Responsive viewports (tablet & mobile)
  await page.setViewportSize({ width: 768, height: 1024 });
  await page.screenshot({ path: "../test-results/e2e-tablet-768.png", fullPage: true });
  await page.setViewportSize({ width: 375, height: 812 });
  await page.screenshot({ path: "../test-results/e2e-mobile-375.png", fullPage: true });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
  expect(overflow).toBeFalsy();
  expect(errors).toEqual([]);
});
