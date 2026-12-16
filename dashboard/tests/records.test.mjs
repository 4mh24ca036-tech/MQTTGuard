import assert from "node:assert/strict";
import test from "node:test";
import {
  buildRunCsv,
  explainRecord,
  reconciles,
  recordsForTable,
  runFileName,
  runFromBatch,
  runFromRejected,
  runFromSingle,
  statusLabel,
} from "../src/records.ts";

const batchSummary = (overrides = {}) => ({
  file_name: "bruteforce.csv",
  total_records: 4,
  mqtt_eligible_records: 1,
  classified_records: 1,
  rejected_records: 1,
  not_eligible_records: 2,
  error_records: 0,
  prediction_counts: { bruteforce: 1, dos: 0, flood: 0, legitimate: 0, malformed: 0, slowite: 0 },
  ineligible_prediction_counts: { bruteforce: 1, dos: 0, flood: 0, legitimate: 1, malformed: 0, slowite: 0 },
  legitimate_records: 0,
  suspicious_records: 1,
  eligibility_counts: { mqtt: 1, no_payload: 2, payload_without_mqtt: 1, invalid_mqtt: 0, undetermined: 0 },
  normalised_values: { "mqtt.msg": 3 },
  processing_seconds: 0.25,
  records_per_second: 16,
  label_column: null,
  chunk_size: 2000,
  records: [
    {
      row_number: 4,
      dataset_label: null,
      status: "classified",
      eligibility: "mqtt",
      eligibility_detail: "The row contains a decoded MQTT message (type 1).",
      prediction: "bruteforce",
      class_id: 0,
      rejection_reason: null,
    },
    {
      row_number: 100,
      dataset_label: null,
      status: "not_eligible",
      eligibility: "no_payload",
      eligibility_detail: "tcp.len is 0: the segment carries no data.",
      prediction: "bruteforce",
      class_id: 0,
      rejection_reason: null,
    },
    {
      row_number: 101,
      dataset_label: null,
      status: "not_eligible",
      eligibility: "payload_without_mqtt",
      prediction: "legitimate",
      class_id: 3,
      rejection_reason: null,
    },
    {
      row_number: 102,
      dataset_label: null,
      status: "rejected",
      eligibility: "undetermined",
      prediction: null,
      class_id: null,
      rejection_reason: "Unseen category in tcp.flags: ['18']",
    },
  ],
  records_truncated: false,
  rejected: [{ row_number: 102, reason: "Unseen category in tcp.flags: ['18']", kind: "unsupported_value" }],
  rejected_truncated: false,
  ...overrides,
});

test("a batch summary becomes one run with every record kept", () => {
  const run = runFromBatch(batchSummary());
  assert.equal(run.totalRecords, 4);
  assert.equal(run.records.length, 4);
  assert.deepEqual(run.records.map((record) => record.rowNumber), [4, 100, 101, 102]);
  assert.equal(reconciles(run), true);
});

test("dataset category comes from the documented file name and is never guessed", () => {
  assert.equal(runFromBatch(batchSummary()).datasetCategory, "bruteforce");
  assert.equal(runFromBatch(batchSummary({ file_name: "test30_reduced.csv" })).datasetCategory, "Not identified");
  assert.equal(runFromBatch(batchSummary({ file_name: "my-export.csv" })).datasetCategory, "Not identified");
});

test("a not-eligible record keeps its model output but says it is not an MQTT verdict", () => {
  const run = runFromBatch(batchSummary());
  const record = run.records.find((item) => item.rowNumber === 100);
  assert.equal(record.prediction, "bruteforce");
  assert.equal(record.status, "not_eligible");
  assert.match(record.explanation, /tcp\.len is 0/);
  assert.match(record.explanation, /not reported as an MQTT attack classification/);
});

test("a rejected record reports the encoder reason and no prediction", () => {
  const run = runFromBatch(batchSummary());
  const record = run.records.find((item) => item.rowNumber === 102);
  assert.equal(record.prediction, null);
  assert.equal(record.status, "rejected");
  assert.match(record.explanation, /Unseen category in tcp\.flags/);
});

test("reconciliation fails when a record is unaccounted for", () => {
  const run = runFromBatch(batchSummary({ total_records: 5 }));
  assert.equal(reconciles(run), false);
});

test("a single eligible row becomes a classified run", () => {
  const run = runFromSingle({
    method: "sample",
    fileName: "flood.csv",
    rowNumber: 4,
    datasetCategory: "flood",
    targetLabel: null,
    eligibility: "mqtt",
    prediction: "flood",
    classId: 2,
  });
  assert.equal(run.classified, 1);
  assert.equal(run.notEligible, 0);
  assert.equal(run.totalRecords, 1);
  assert.equal(reconciles(run), true);
  assert.equal(run.predictionCounts.flood, 1);
});

test("a single row without an MQTT message is counted as not eligible", () => {
  const run = runFromSingle({
    method: "sample",
    fileName: "bruteforce.csv",
    rowNumber: 100,
    datasetCategory: "bruteforce",
    targetLabel: null,
    eligibility: "no_payload",
    prediction: "bruteforce",
    classId: 0,
  });
  assert.equal(run.classified, 0);
  assert.equal(run.notEligible, 1);
  assert.equal(run.predictionCounts.bruteforce, undefined);
  assert.equal(reconciles(run), true);
});

test("a refused single row is reported, not dropped", () => {
  const run = runFromRejected({
    method: "advanced",
    fileName: "advanced-form",
    rowNumber: 1,
    datasetCategory: "Not identified",
    eligibility: "undetermined",
    reason: "tcp.flags is blank and the saved vocabulary has no empty value.",
  });
  assert.equal(run.rejected, 1);
  assert.equal(run.records[0].prediction, null);
  assert.match(run.records[0].explanation, /tcp\.flags is blank/);
  assert.equal(reconciles(run), true);
});

test("the export keeps row numbers and the documented columns", () => {
  const run = runFromBatch(batchSummary());
  const lines = buildRunCsv(run).trimEnd().split("\n");
  assert.equal(lines.length, 5);
  assert.equal(
    lines[0],
    "row_number,dataset_category,target_label,mqtt_eligibility,model_prediction,status,explanation",
  );
  assert.ok(lines[1].startsWith("4,bruteforce,,mqtt,bruteforce,classified,\"Decoded MQTT message present."));
  assert.ok(lines[2].startsWith("100,bruteforce,,no_payload,bruteforce,not_eligible,"));
  assert.ok(lines[4].startsWith("102,bruteforce,,undetermined,,rejected,"));
});

test("the export quotes commas and quotes taken from explanations", () => {
  const csv = buildRunCsv(
    runFromSingle({
      method: "manual",
      fileName: "manual-entry",
      rowNumber: 1,
      datasetCategory: "Not identified",
      targetLabel: "flood, \"burst\"",
      eligibility: "mqtt",
      prediction: "flood",
      classId: 2,
    }),
  );
  const line = csv.trimEnd().split("\n")[1];
  assert.ok(line.includes('"flood, ""burst"""'));
  assert.ok(line.includes('The saved model returned ""flood"".'));
});

test("status labels and explanations are written for people", () => {
  assert.equal(statusLabel("classified"), "Classified");
  assert.equal(statusLabel("not_eligible"), "Not eligible");
  assert.equal(statusLabel("rejected"), "Rejected");
  assert.equal(statusLabel("error"), "Error");
  assert.match(
    explainRecord({ status: "error", eligibility: "mqtt", prediction: null, rejectionReason: "boom" }),
    /Processing error: boom/,
  );
});

test("the table is capped without changing the run", () => {
  const run = runFromBatch(batchSummary());
  assert.equal(recordsForTable(run, 2).length, 2);
  assert.equal(run.records.length, 4);
});

test("the download is named after the analysed file", () => {
  assert.equal(runFileName(runFromBatch(batchSummary())), "bruteforce-predictions.csv");
  assert.equal(runFileName(runFromBatch(batchSummary({ file_name: "UPPER.CSV" }))), "UPPER-predictions.csv");
});
