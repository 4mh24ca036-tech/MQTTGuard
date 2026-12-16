import assert from "node:assert/strict";
import test from "node:test";
import {
  attackDistribution,
  classDistribution,
  classOrder,
  formatCount,
  formatSeconds,
  maximumTableRows,
  maximumUploadBytes,
  percentOf,
  resultFileName,
  resultsTableRows,
  validateCsvFile,
} from "../src/batchTools.ts";

const record = (overrides) => ({
  row_number: 1,
  dataset_label: null,
  status: "classified",
  eligibility: "mqtt",
  prediction: "legitimate",
  class_id: 3,
  rejection_reason: null,
  ...overrides,
});

const summary = (overrides = {}) => ({
  file_name: "sample.csv",
  total_records: 4,
  mqtt_eligible_records: 3,
  classified_records: 2,
  rejected_records: 0,
  not_eligible_records: 2,
  error_records: 0,
  prediction_counts: { bruteforce: 0, dos: 1, flood: 0, legitimate: 2, malformed: 0, slowite: 0 },
  ineligible_prediction_counts: { bruteforce: 1, dos: 0, flood: 0, legitimate: 1, malformed: 0, slowite: 0 },
  legitimate_records: 2,
  suspicious_records: 1,
  eligibility_counts: { mqtt: 2, no_payload: 1, payload_without_mqtt: 1, invalid_mqtt: 0, undetermined: 0 },
  normalised_values: { "mqtt.msg": 2 },
  processing_seconds: 0.5,
  records_per_second: 8,
  label_column: null,
  chunk_size: 2000,
  records: [
    record({ row_number: 1 }),
    record({ row_number: 2, prediction: "dos", class_id: 1 }),
    record({ row_number: 3, prediction: "bruteforce", class_id: 0, status: "not_eligible", eligibility: "no_payload" }),
    record({ row_number: 4, prediction: "legitimate", class_id: 3, status: "not_eligible", eligibility: "payload_without_mqtt" }),
  ],
  records_truncated: false,
  rejected: [],
  rejected_truncated: false,
  ...overrides,
});

test("validates the selected file before any upload", () => {
  assert.equal(validateCsvFile(null), "Choose a CSV file first.");
  assert.match(validateCsvFile({ name: "features.txt", size: 10 }), /\.csv/);
  assert.match(validateCsvFile({ name: "features.csv", size: 0 }), /empty/);
  assert.match(validateCsvFile({ name: "features.csv", size: maximumUploadBytes + 1 }), /50 MB/);
  assert.equal(validateCsvFile({ name: "features.csv", size: 1024 }), null);
});

test("keeps the label_mapping class order for every chart", () => {
  assert.deepEqual(classOrder, ["bruteforce", "dos", "flood", "legitimate", "malformed", "slowite"]);

  const bars = classDistribution(summary());
  assert.deepEqual(bars.map((bar) => bar.name), classOrder);
  const legitimate = bars.find((bar) => bar.name === "legitimate");
  assert.equal(legitimate.count, 2);
  assert.equal(legitimate.percent, 100);
  assert.equal(bars.find((bar) => bar.name === "flood").count, 0);
});

test("attack chart uses suspicious records as its denominator", () => {
  const bars = attackDistribution(summary());
  assert.deepEqual(bars.map((bar) => bar.name), ["bruteforce", "dos", "flood", "malformed", "slowite"]);
  assert.equal(bars.find((bar) => bar.name === "dos").percent, 100);
  assert.equal(attackDistribution(summary({ suspicious_records: 0 }))[0].percent, 0);
  assert.equal(percentOf(1, 0), 0);
});

test("caps the visible table without changing the returned rows", () => {
  const records = Array.from({ length: maximumTableRows + 5 }, (_, index) => record({ row_number: index + 1 }));
  const data = summary({ records });
  assert.equal(resultsTableRows(data).length, maximumTableRows);
  assert.equal(data.records.length, records.length);
});

test("names the download after the analysed file", () => {
  assert.equal(resultFileName(summary()), "sample-predictions.csv");
  assert.equal(resultFileName(summary({ file_name: "UPPER.CSV" })), "UPPER-predictions.csv");
  assert.equal(resultFileName(summary({ file_name: "" })), "batch-predictions.csv");
});

test("formats processing time for the summary cards", () => {
  assert.equal(formatSeconds(0.4125), "413 ms");
  assert.equal(formatSeconds(12.345), "12.35 s");
  assert.equal(formatSeconds(75), "1 min 15 s");
  assert.equal(formatSeconds(Number.NaN), "—");
});

test("formats large record counts without grouping surprises", () => {
  assert.equal(formatCount(0), "0");
  assert.equal(formatCount(99290), "99,290");
  assert.equal(formatCount(3624354), "3,624,354");
});
