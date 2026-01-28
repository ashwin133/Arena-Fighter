import { test, expect } from "@playwright/test";

const resolveBaseUrls = () => {
  if (process.env.POC_BASE_URL) {
    return [process.env.POC_BASE_URL];
  }
  if (process.env.ACT === "true") {
    return [
      "http://host.docker.internal:8080",
      "http://localhost:8080",
      "http://127.0.0.1:8080",
    ];
  }
  return ["http://127.0.0.1:8080", "http://localhost:8080"];
};

const gotoWithFallback = async (page, path) => {
  const baseUrls = resolveBaseUrls();
  let lastError;
  for (const baseUrl of baseUrls) {
    try {
      await page.goto(new URL(path, baseUrl).toString());
      return;
    } catch (err) {
      lastError = err;
    }
  }
  throw lastError;
};

test("authenticates and connects to the websocket", async ({ page }) => {
  const email = `pilot-${Date.now()}@example.com`;
  const password = "supersecret";

  await gotoWithFallback(page, "/client");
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
