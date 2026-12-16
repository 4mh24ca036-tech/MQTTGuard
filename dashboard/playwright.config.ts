import { defineConfig, devices } from "@playwright/test";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const dashboardDirectory = fileURLToPath(new URL(".", import.meta.url));
const projectRoot = resolve(dashboardDirectory, "..");
const pythonExecutable = process.env.MQTTGUARD_PYTHON ??
  resolve(projectRoot, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const viteEntryPoint = resolve(dashboardDirectory, "node_modules", "vite", "bin", "vite.js");

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { outputFolder: "playwright-report", open: "never" }]],
  outputDir: "test-results",
  use: {
    baseURL: "http://127.0.0.1:4173",
    trace: "retain-on-failure",
    ...devices["Desktop Chrome"],
  },
  webServer: [
    {
      command: `"${pythonExecutable}" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`,
      cwd: projectRoot,
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
      stdout: "pipe",
      stderr: "pipe",
    },
    {
      command: `"${process.execPath}" "${viteEntryPoint}" --host 127.0.0.1 --port 4173 --strictPort`,
      cwd: dashboardDirectory,
      url: "http://127.0.0.1:4173",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
      stdout: "pipe",
      stderr: "pipe",
    },
  ],
});
