import { defineConfig } from "@playwright/test";

const isAct = process.env.ACT === "true";
const baseURL =
  process.env.CLIENT_BASE_URL ??
  process.env.POC_BASE_URL ??
  (isAct ? "http://host.docker.internal:8080" : "http://127.0.0.1:8080");

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 30_000,
  use: {
    baseURL,
    trace: "retain-on-failure",
  },
});
