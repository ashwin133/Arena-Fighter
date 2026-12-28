import { expect, test } from "@playwright/test";

test("replays an actual saved batch after the training process exits", async ({ page }) => {
  await page.goto("/viewer.html");
  await expect(page.getByRole("heading", { name: /Episode 2/ })).toBeVisible();
  const canvas = page.getByRole("img", { name: "Recorded arena" });
  await expect(canvas).toBeVisible();
  const seek = page.getByRole("slider");
  await page.getByRole("button", { name: "Next tick" }).click();
  await expect(seek).toHaveValue("1");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  await expect.poll(async () => Number(await seek.inputValue())).toBeGreaterThan(2);
  await page.getByRole("button", { name: "Pause" }).click();
  const pixels = () => canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => resolve())));
  const paused = await pixels();
  await page.waitForTimeout(100);
  expect(await pixels()).toBe(paused);
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await expect(seek).toHaveValue("0");
  await page.getByRole("button", { name: "evaluation", exact: true }).click();
  await expect(page.getByRole("heading", { name: /Eval 4/ })).toBeVisible();
  await page.getByRole("button", { name: /Final 4/ }).click();
  await expect(page.getByRole("heading", { name: /Final 4/ })).toBeVisible();
});

test("follows the latest completed recording", async ({ page }) => {
  await page.goto("/viewer.html");
  await page.getByLabel("Viewer mode").selectOption("follow");
  await expect(page.getByRole("heading", { name: /Final 4/ })).toBeVisible();
  await page.getByRole("button", { name: "training", exact: true }).click();
  await expect(page.getByRole("heading", { name: /Episode 4/ })).toBeVisible();
});

test("compares all training episodes and separates same-index evaluation batches", async ({
  page,
}) => {
  await page.goto("/viewer.html");
  await page.getByLabel("Viewer mode").selectOption("metrics");
  await expect(page.getByText("Periodic · 4")).toBeVisible();
  await expect(page.getByText("Final · 4")).toBeVisible();
  await expect(page.getByLabel("Episode A").locator("option")).toHaveCount(4);
  await page.getByLabel("Episode B").selectOption("1");
  await expect(page.getByLabel("Episode B")).toHaveValue("1");
});

test("inspects the recorded decision and pins a conditional firing probability", async ({
  page,
}) => {
  await page.goto("/viewer.html");
  await page.getByLabel("Next tick").click();
  await expect(page.getByText(/Sampled action/)).toBeVisible();
  await page.getByRole("button", { name: /^South / }).click();
  await expect(page.getByText("Given South")).toBeVisible();
  await page.getByLabel("Next tick").click();
  await expect(page.getByText("Given South")).toBeVisible();
  await page.getByText(/Observation ·/).click();
  await expect(page.getByText(/Agent x/)).toBeVisible();
});

test("uses the current recording only and supports a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/viewer.html");
  const trails = page.getByRole("button", { name: "Trails" });
  await trails.click();
  await expect(trails).toHaveAttribute("aria-pressed", "false");
  await page.getByLabel("Playback speed").selectOption("0.5");
  await page.getByLabel("Seek to tick").fill("20");
  await expect(page.getByText(/tick 19 → 20/)).toBeVisible();
  await page.getByRole("button", { name: /Episode 4/ }).click();
  await expect(page.getByRole("slider")).toHaveValue("0");
  await expect(page.getByText(/Initial state/)).toBeVisible();
  expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(390);
});
