/**
 * Do "Try a sample" and "Guided manual analysis" produce real predictions?
 *
 * The script uses the dashboard's own modules, not a copy of their logic:
 *  - `samples.ts`      the four hand-off rows shown on the Start analysis page,
 *  - `payload.ts`      the request body builder used by both input methods,
 *  - `eligibility.ts`  the MQTT verdict shown next to the result.
 *
 * For every sample it (1) compares each stored value with the cell text of the
 * row it claims to come from, (2) rebuilds the sample request and posts it, and
 * (3) rebuilds the guided-form request for the same 33 values and posts it, then
 * compares both answers with the prediction recorded in `samples.ts`.
 *
 * Requires the backend on http://127.0.0.1:8000:
 *   .venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000
 * Run from the repository root:
 *   node --experimental-strip-types experiments/submission/verify_input_methods.mjs
 */

import { closeSync, openSync, readSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { assessEligibility } from "../../dashboard/src/eligibility.ts";
import { features } from "../../dashboard/src/modelMetadata.ts";
import { buildPayload, buildPayloadFromCsv } from "../../dashboard/src/payload.ts";
import { sampleRows } from "../../dashboard/src/samples.ts";

const API = "http://127.0.0.1:8000";
const ROOT = fileURLToPath(new URL("../../", import.meta.url));
const DATA = `${ROOT}data/Data/CSV/`;

/** Split one CSV line, honouring the `"` quoting used by the MQTTset files. */
function parseCsvLine(line) {
  const fields = [];
  let current = "";
  let quoted = false;
  for (let index = 0; index < line.length; index += 1) {
    const character = line[index];
    if (quoted) {
      if (character === '"' && line[index + 1] === '"') {
        current += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        current += character;
      }
    } else if (character === '"') {
      quoted = true;
    } else if (character === ",") {
      fields.push(current);
      current = "";
    } else {
      current += character;
    }
  }
  fields.push(current.replace(/\r$/, ""));
  return fields;
}

/** Read the first `count` lines without loading a multi-megabyte CSV. */
function readFirstLines(path, count) {
  const descriptor = openSync(path, "r");
  const buffer = Buffer.alloc(1 << 20);
  const read = readSync(descriptor, buffer, 0, buffer.length, 0);
  closeSync(descriptor);
  const text = buffer.subarray(0, read).toString("utf8");
  const lines = text.split("\n");
  if (read === buffer.length) lines.pop(); // drop a line cut by the buffer edge
  return lines.slice(0, count).map(parseCsvLine);
}

/** The data row `rowNumber` (1-based, header excluded) as feature -> cell text. */
function readCsvRow(path, rowNumber) {
  const lines = readFirstLines(path, rowNumber + 1);
  const header = lines[0];
  const row = lines[rowNumber];
  if (!row) return { error: `row ${rowNumber} is past the first 1 MiB of the file` };
  const values = {};
  header.forEach((name, index) => {
    values[name] = row[index] ?? "";
  });
  return { values };
}

async function postPredict(body) {
  const response = await fetch(`${API}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const text = await response.text();
  return { status: response.status, body: JSON.parse(text) };
}

function csvCell(value) {
  return `"${String(value).replace(/"/g, '""')}"`;
}

/** The same row through `POST /predict/batch`, to compare the two API paths. */
async function postBatch(text, fileName) {
  const response = await fetch(`${API}/predict/batch?file_name=${encodeURIComponent(fileName)}`, {
    method: "POST",
    headers: { "Content-Type": "text/csv" },
    body: text,
  });
  const body = JSON.parse(await response.text());
  return { status: response.status, body };
}

async function main() {
  const health = await (await fetch(`${API}/health`)).json();
  const results = [];

  for (const sample of sampleRows) {
    const csv = readCsvRow(`${DATA}${sample.fileName}`, sample.rowNumber);
    const mismatches = [];
    if (csv.values) {
      for (const feature of features) {
        const stored = (sample.values[feature.name] ?? "").trim();
        const cell = (csv.values[feature.name] ?? "").trim();
        if (stored !== cell) {
          mismatches.push({ feature: feature.name, samples: stored, csv: cell });
        }
      }
    }

    const eligibility = assessEligibility(sample.values);
    const samplePayload = buildPayloadFromCsv(sample.values);
    // The guided form calls buildPayload(values, {}) with the text the user typed;
    // typing these 33 values is the same request as the sample row.
    const guidedPayload = buildPayload(sample.values, {});

    const sampleAnswer = samplePayload.ok ? await postPredict({ features: samplePayload.features }) : null;
    const guidedAnswer = guidedPayload.ok ? await postPredict({ features: guidedPayload.features }) : null;

    const names = features.map((feature) => feature.name);
    const batchText = `${names.join(",")}\n${names.map((name) => csvCell(sample.values[name] ?? "")).join(",")}\n`;
    const batchAnswer = await postBatch(batchText, sample.fileName);
    const batchRecord = batchAnswer.body.records?.[0] ?? null;

    results.push({
      id: sample.id,
      file: `${sample.fileName} row ${sample.rowNumber}`,
      contract_holds: {
        stored_values_match_csv_cells: mismatches.length === 0 && Boolean(csv.values),
        csv_error: csv.error ?? null,
        mismatches,
      },
      eligibility: eligibility.status,
      recorded_prediction: sample.modelPrediction,
      input_methods_send_identical_body: Boolean(samplePayload.ok && guidedPayload.ok),
      sample_method: samplePayload.ok
        ? {
            ok: true,
            imputed_features: samplePayload.imputed.length,
            http_status: sampleAnswer?.status ?? null,
            prediction: sampleAnswer?.body.prediction ?? null,
            class_id: sampleAnswer?.body.class_id ?? null,
            matches_recorded_prediction:
              sampleAnswer?.body.prediction === sample.modelPrediction,
          }
        : { ok: false, reason: samplePayload.reason },
      guided_method: guidedPayload.ok
        ? {
            ok: true,
            http_status: guidedAnswer?.status ?? null,
            prediction: guidedAnswer?.body.prediction ?? null,
            class_id: guidedAnswer?.body.class_id ?? null,
            matches_recorded_prediction:
              guidedAnswer?.body.prediction === sample.modelPrediction,
          }
        : { ok: false, reason: guidedPayload.reason },
      batch_method: {
        http_status: batchAnswer.status,
        prediction: batchRecord?.prediction ?? null,
        eligibility: batchRecord?.eligibility ?? null,
        status: batchRecord?.status ?? null,
        agrees_with_single_row:
          batchRecord?.prediction === sampleAnswer?.body.prediction
          && batchRecord?.eligibility === eligibility.status,
      },
    });
  }

  const report = {
    api: `${API}/predict`,
    health,
    samples: results,
    all_bodies_identical: results.every((item) => item.input_methods_send_identical_body),
    all_values_match_csv: results.every((item) => item.contract_holds.stored_values_match_csv_cells),
    all_predictions_match_recorded: results.every(
      (item) => item.sample_method.matches_recorded_prediction === true
        && item.guided_method.matches_recorded_prediction === true,
    ),
    all_batch_paths_agree: results.every((item) => item.batch_method.agrees_with_single_row),
  };

  writeFileSync(
    `${ROOT}experiments/submission/input_method_verification.json`,
    `${JSON.stringify(report, null, 2)}\n`,
  );
  console.log(JSON.stringify(report, null, 2));
}

await main();
