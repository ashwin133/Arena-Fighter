import { expect, test } from "@playwright/test";

test("registers, selects a lobby, and connects to the arena", async ({ page }) => {
  const email = `pilot-${Date.now()}@example.com`;

  await page.goto("/client");
  const musicButton = page.getByRole("button", { name: "Turn soundtrack on" });
  await expect(musicButton).toHaveAttribute("aria-pressed", "false");
  await musicButton.click();
  await expect(page.getByRole("button", { name: "Turn soundtrack off" }))
    .toHaveAttribute("aria-pressed", "true");

  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Access phrase").fill("supersecret");
  await page.getByRole("button", { name: "Create pilot identity" }).click();

  await expect(page.getByRole("heading", { name: "Choose your arena." })).toBeVisible();
  await expect(page.getByText(email)).toBeVisible();
  await expect(page.getByRole("button", { name: "Turn soundtrack off" }))
    .toHaveAttribute("aria-pressed", "true");

  await page.locator("#playBtn").click();

  await expect(page.locator("#wsState")).toContainText("Live", { timeout: 10_000 });
  await expect(page.locator("#runId")).toContainText("lobby-");
  const arena = page.getByRole("img", { name: "Live Arena Fighter match" });
  await expect(arena).toBeVisible();
  // A mounted canvas stays transparent if the animation loop fails before drawing.
  await expect.poll(() => arena.evaluate((canvas: HTMLCanvasElement) => {
    const context = canvas.getContext("2d");
    const pixel = context?.getImageData(canvas.width / 2, canvas.height / 2, 1, 1);
    return pixel?.data[3] ?? 0;
  })).toBeGreaterThan(0);
  await expect(page.getByRole("button", { name: "Turn soundtrack off" }))
    .toHaveAttribute("aria-pressed", "true");
});
