import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";
import { writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { features } from "../../src/modelMetadata.ts";
import { sampleRows } from "../../src/samples.ts";

const bruteforceCsv = fileURLToPath(new URL("../../../data/Data/CSV/bruteforce.csv", import.meta.url));
const floodCsv = fileURLToPath(new URL("../../../data/Data/CSV/flood.csv", import.meta.url));

const featureNames = features.map((feature) => feature.name);

/** A CSV row built from a verified sample so every value is inside the vocabulary. */
function rowFromSample(overrides: Record<string, string>, label: string): string {
  const values = featureNames.map((name) =>
    name in overrides ? overrides[name] : (sampleRows[0].values[name] ?? ""),
  );
  return [...values, label].join(",");
}

function writeTwoRowCsv(): string {
  const path = join(tmpdir(), `mqttguard-eligibility-${Date.now()}.csv`);
  const header = [...featureNames, "target"].join(",");
  const mqttRow = rowFromSample({}, "bruteforce");
  const blankFlagsRow = rowFromSample({ "tcp.flags": "" }, "malformed");
  writeFileSync(path, [header, mqttRow, blankFlagsRow].join("\n") + "\n");
  return path;
}

async function openSection(page: Page, button: string, heading: string | RegExp) {
  await page.getByRole("button", { name: button, exact: true }).click();
  await expect(page.getByRole("heading", { name: heading })).toBeVisible();
}

async function openMethod(page: Page, name: RegExp) {
  await page.locator(".method-tabs").getByRole("tab", { name }).click();
}

async function analyseSample(page: Page, title: string) {
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await page
    .locator(".sample-card")
    .filter({ hasText: title })
    .getByRole("button", { name: /Analyze this row/ })
    .click();
  await expect(page.locator(".verdict-panel")).toBeVisible({ timeout: 30_000 });
}

test("the overview introduces the tool and its saved evaluation", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { level: 1 })).toContainText("Network Traffic Security Analysis");
  await expect(
    page.getByText(
      "Analyze network traffic and identify patterns that may indicate suspicious MQTT activity.",
    ),
  ).toBeVisible();
  await expect(page.getByText("Packet eligibility", { exact: true })).toBeVisible();
  await expect(page.getByText("Model output", { exact: true })).toBeVisible();
  await expect(page.getByText("Input features", { exact: true })).toBeVisible();
  await expect(page.getByText("Accuracy", { exact: true })).toBeVisible();
});

test("all seven sections open and every navigation control has a name", async ({ page }) => {
  await page.goto("/");

  const navItems = page.locator(".side-nav .nav-item");
  await expect(navItems).toHaveCount(7);
  for (let index = 0; index < 7; index += 1) {
    expect((await navItems.nth(index).innerText()).trim().length).toBeGreaterThan(0);
  }

  const sections: { button: string; heading: string | RegExp }[] = [
    { button: "Start Analysis", heading: "Start analysis" },
    { button: "Analysis History", heading: "Analysis history" },
    { button: "Model Performance", heading: "Model performance" },
    { button: "Attack Categories", heading: "Attack categories" },
    { button: "Advanced Tools", heading: "Technical feature form" },
    { button: "About MQTTGuard", heading: "About MQTTGuard" },
    { button: "Overview", heading: /MQTTGuard/ },
  ];

  for (const section of sections) {
    await openSection(page, section.button, section.heading);
  }
});

test("backend health is displayed through the Vite proxy", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText("Backend connected")).toBeVisible();
  await expect(page.getByText("Loaded", { exact: true })).toBeVisible();
  await expect(page.getByText("PREDICTION API CONNECTED")).toBeVisible();
});

test("attack categories explain each class and guard the dataset category", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Attack Categories", "Attack categories");

  for (const [name, classId] of [
    ["Legitimate", 3],
    ["Bruteforce", 0],
    ["DoS", 1],
    ["Flood", 2],
    ["Malformed", 4],
    ["Slowite", 5],
  ]) {
    const card = page.locator(".category-card").filter({ has: page.getByRole("heading", { name, exact: true }) });
    await expect(card).toContainText(`CLASS ${classId}`);
  }

  await expect(page.getByText(/This category describes the source dataset\./)).toBeVisible();
  await expect(page.locator(".eligibility-explainer")).toContainText(
    "Most missed attack rows contain no MQTT message",
  );
});

test("a verified sample row is classified as an MQTT result", async ({ page }) => {
  await analyseSample(page, "Bruteforce connection attempt");

  await expect(page.locator(".verdict-panel")).toContainText(
    "This record carried a decoded MQTT message and was classified.",
  );
  const row = page.locator(".result-table tbody tr").first();
  await expect(row).toContainText("MQTT message present");
  await expect(row).toContainText("Bruteforce");
  await expect(row.locator(".status-pill")).toHaveText("Classified");
  await expect(page.getByRole("button", { name: "Download results CSV" })).toBeVisible();
});

test("a sample row without an MQTT message is reported as not eligible", async ({ page }) => {
  await analyseSample(page, "TCP segment with no MQTT message");

  await expect(page.locator(".verdict-panel")).toContainText(
    "This record could not support an MQTT classification",
  );
  const row = page.locator(".result-table tbody tr").first();
  await expect(row).toContainText("No TCP payload");
  await expect(row).toContainText("Bruteforce");
  await expect(row.locator(".status-pill")).toHaveText("Not eligible");
  await expect(row.locator(".result-explanation")).toContainText(
    "not reported as an MQTT attack classification",
  );
});

test("completed runs appear in the analysis history", async ({ page }) => {
  await analyseSample(page, "Flooding connection attempt");
  await openSection(page, "Analysis History", "Analysis history");

  const card = page.locator(".history-card").first();
  await expect(card).toContainText("flood.csv");
  await expect(card).toContainText(/sample row/i);

  await page.getByRole("button", { name: "Hide details" }).click();
  await expect(page.locator(".result-table")).toHaveCount(0);
  await page.getByRole("button", { name: "Show details" }).click();
  await expect(page.locator(".result-table")).toBeVisible();
});

test("uploading a real class CSV accounts for every record", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Upload network data/);

  await page.route("**/predict/batch**", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 700));
    await route.continue();
  });

  await page.getByLabel("CSV file").setInputFiles(floodCsv);
  await expect(page.getByText(/This category describes the source dataset\./)).toBeVisible();
  await page.getByRole("button", { name: "Analyze file" }).click();

  await expect(page.locator(".batch-progress")).toBeVisible();
  await expect(page.locator(".verdict-panel")).toBeVisible({ timeout: 120_000 });

  await expect(page.locator(".metric-card").filter({ hasText: "Total records" })).toContainText("613");
  await expect(page.locator(".verdict-panel")).toContainText("Every record is accounted for exactly once");
  await expect(page.locator(".metric-card").filter({ hasText: "Not eligible" })).not.toContainText(/\b0$/);

  const table = page.locator(".result-table");
  await expect(table.locator("thead")).toContainText("Row number");
  await expect(table.locator("thead")).toContainText("Dataset category");
  await expect(table.locator("thead")).toContainText("MQTT eligibility");
  await expect(table.locator("thead")).toContainText("Model prediction");
  await expect(table.locator("thead")).toContainText("Status");
  await expect(table.locator("thead")).toContainText("Explanation");
  await expect(table.locator("tbody tr").first()).toContainText("flood");

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download results CSV" }).click();
  expect((await download).suggestedFilename()).toBe("flood-predictions.csv");
});

test("a new analysis clears the previous result while it runs", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");

  // First result: one verified sample row, which names its own source file.
  await page
    .locator(".sample-card")
    .filter({ hasText: "Bruteforce connection attempt" })
    .getByRole("button", { name: /Analyze this row/ })
    .click();
  await expect(page.locator(".verdict-panel")).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".result-source")).toContainText("bruteforce.csv");

  // Hold the batch request open so the in-flight state can be observed.
  await page.route("**/predict/batch**", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 2_000));
    await route.continue();
  });

  await openMethod(page, /Upload network data/);
  await page.getByLabel("CSV file").setInputFiles(floodCsv);
  await page.getByRole("button", { name: "Analyze file" }).click();

  // The previous result is removed when the new analysis starts, so it cannot be
  // read as the outcome of the file that is currently being processed.
  await expect(page.locator(".batch-progress")).toBeVisible();
  await expect(page.locator(".verdict-panel")).toHaveCount(0);
  await expect(page.locator(".result-table")).toHaveCount(0);

  // The finished result names the file it came from.
  await expect(page.locator(".verdict-panel")).toBeVisible({ timeout: 120_000 });
  await expect(page.locator(".result-source")).toContainText("flood.csv");
  await expect(page.locator(".result-source")).not.toContainText("bruteforce.csv");
});

test("a rejected row keeps its number, reason and separate target label", async ({ page }) => {
  test.setTimeout(120_000);
  const csvPath = writeTwoRowCsv();
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Upload network data/);

  await page.getByLabel("CSV file").setInputFiles(csvPath);
  await page.getByRole("button", { name: "Analyze file" }).click();

  await expect(page.locator(".verdict-panel")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".metric-card").filter({ hasText: "Total records" })).toContainText("2");
  await expect(page.locator(".metric-card").filter({ hasText: "Classified" })).toContainText("1");
  await expect(page.locator(".metric-card").filter({ hasText: "Rejected" })).toContainText("1");

  await expect(page.locator(".label-column-note")).toContainText("Label column detected");
  const table = page.locator(".result-table");
  await expect(table.locator("thead")).toContainText("Target label (from file)");
  await expect(table.locator("tbody tr")).toHaveCount(2);
  await expect(table.locator("tbody tr").nth(0)).toContainText("bruteforce");
  await expect(table.locator("tbody tr").nth(1)).toContainText("malformed");
  await expect(table.locator("tbody tr").nth(1).locator(".status-pill")).toHaveText("Rejected");
  await expect(page.locator(".batch-rejections")).toContainText("tcp.flags");
});

test("a non-CSV upload is refused before any request", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Upload network data/);

  await page.getByLabel("CSV file").setInputFiles({
    name: "notes.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("tcp.len\n0\n"),
  });
  await page.getByRole("button", { name: "Analyze file" }).click();

  await expect(page.getByRole("alert")).toContainText("Select a .csv file.");
});

test("the guided form previews the MQTT verdict before sending anything", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Guided manual analysis/);

  const preview = page.locator(".eligibility-preview");
  await expect(preview).toContainText("MQTT eligibility unknown");

  await page.getByLabel(/TCP payload length/).fill("0");
  await expect(preview).toContainText("No TCP payload");

  await page.getByLabel(/TCP payload length/).fill("12");
  await page.getByLabel(/Message type/).selectOption("1");
  await expect(preview).toContainText("MQTT message present");
});

test("the guided form refuses a value the saved schema cannot hold", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Guided manual analysis/);

  await page.getByLabel(/^TCP flags/).selectOption("0x00000018");
  await page.getByLabel(/TCP payload length/).fill("12");
  await page.getByLabel(/Message type/).selectOption("1");
  await page.getByLabel(/Remaining length/).fill("abc");

  await page.getByRole("button", { name: "Classify this packet" }).click();
  await expect(page.getByRole("alert")).toContainText("mqtt.len must be a number");
});

test("a blank TCP flags value in the guided form is reported, not invented", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await openMethod(page, /Guided manual analysis/);

  await page.getByRole("button", { name: "Classify this packet" }).click();
  await expect(page.getByRole("alert")).toContainText("tcp.flags is blank");
});

test("the advanced tools keep the technical form and report a TCP-only row", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Advanced Tools", "Technical feature form");

  await expect(page.locator(".feature-field")).toHaveCount(33);

  await page.getByLabel("CSV file").setInputFiles(bruteforceCsv);
  await page.getByLabel("Data row").fill("10");
  await page.getByRole("button", { name: "Load row" }).click();
  await expect(page.getByRole("status")).toContainText("data row 10");

  await page.getByRole("button", { name: "Classify traffic" }).click();
  const row = page.locator(".result-table tbody tr").first();
  await expect(row.locator(".status-pill")).toHaveText("Not eligible");
  await expect(row).toContainText("No TCP payload");
});

test("API errors are shown as readable messages", async ({ page }) => {
  await page.route("**/predict", (route) =>
    route.fulfill({
      status: 422,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Simulated unsupported category" }),
    }),
  );

  await page.goto("/");
  await openSection(page, "Start Analysis", "Start analysis");
  await page
    .locator(".sample-card")
    .filter({ hasText: "Bruteforce connection attempt" })
    .getByRole("button", { name: /Analyze this row/ })
    .click();

  await expect(page.getByRole("alert")).toContainText("Simulated unsupported category");
});

test("model performance shows the eligibility comparison", async ({ page }) => {
  await page.goto("/");
  await openSection(page, "Model Performance", "Model performance");

  await expect(page.locator(".eligibility-explainer")).toContainText(
    "When a decoded MQTT message is present",
  );
  await expect(page.locator(".eligibility-explainer")).toContainText("98.80%");
  await expect(page.locator(".confusion-table")).toBeVisible();
  await expect(page.getByText("Weighted F1", { exact: true })).toBeVisible();
});

test("backend connection failure leaves the dashboard usable", async ({ page }) => {
  await page.route("**/health", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Simulated backend unavailable" }),
    }),
  );

  await page.goto("/");
  await expect(page.getByText("Backend offline")).toBeVisible();
  await expect(page.getByText("PREDICTION API DISCONNECTED")).toBeVisible();

  await openSection(page, "Start Analysis", "Start analysis");
  await expect(page.getByRole("button", { name: /Analyze this row/ }).first()).toBeVisible();
});

test("the mobile layout keeps navigation and the sample action reachable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  const mobileNav = page.locator(".mobile-nav");
  await expect(mobileNav).toBeVisible();
  await mobileNav.getByRole("button", { name: "Start Analysis", exact: true }).click();

  await expect(page.getByRole("heading", { name: "Start analysis" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Analyze this row/ }).first()).toBeVisible();
});
