import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const output = mkdtempSync(join(tmpdir(), "arena-viewer-"));

export default defineConfig({
  testDir: "./tests/viewer",
  use: { baseURL: "http://127.0.0.1:5197", trace: "retain-on-failure" },
  webServer: [
    {
      cwd: "../game_server",
      command: `uv run --locked --group training python -m training.train --diagnostics --episodes 4 --round-length-seconds 3 --record-every 2 --record-evaluations --eval-episodes 1 --eval-interval 4 --output-dir "${output}" && uv run --locked --group training python -m training.viewer_api --port 8012 --runs "${output}/runs"`,
      url: "http://127.0.0.1:8012/viewer/runs",
    },
    {
      env: { VIEWER_PORT: "8012" },
      command: "node_modules/.bin/vite --host 127.0.0.1 --port 5197 --strictPort",
      url: "http://127.0.0.1:5197/viewer.html",
    },
  ],
});
