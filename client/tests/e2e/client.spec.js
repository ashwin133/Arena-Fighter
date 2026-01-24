import { test, expect } from "@playwright/test";

test("authenticates and connects to the websocket", async ({ page }) => {
  const email = `pilot-${Date.now()}@example.com`;
  const password = "supersecret";

  await page.goto("/client");
  await page.fill("#email", email);
  await page.fill("#password", password);
  await page.click("#registerBtn");

  await expect(page.locator("#authInfo")).toContainText(email);

  await page.click("#playBtn");

  await expect(page.locator("#wsState")).toHaveText("Live", {
    timeout: 10000,
  });
  await expect(page.locator("#runId")).not.toHaveText("--");
});
