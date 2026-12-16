import assert from "node:assert/strict";
import { openAsBlob } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { features } from "../src/modelMetadata.ts";
import { mapCsvSample, readCsvSample } from "../src/csvTools.ts";

const csvDirectory = fileURLToPath(new URL("../../data/Data/CSV/", import.meta.url));

const rowValues = () => features.map((feature) => {
  if (feature.name === "mqtt.conack.flags") return "0x00000000";
  if (feature.name === "mqtt.conflags") return "0";
  if (feature.name === "mqtt.hdrflags") return "0x00000010";
  if (feature.name === "mqtt.msg") return "24746f706963";
  if (feature.name === "mqtt.protoname") return "MQTT";
  if (feature.inputKind === "string") return "0x00000002";
  return "0";
});

test("maps the exact model feature order, preserving scalar kinds and recognized label", () => {
  const headers = [...features.map((feature) => feature.name), "Label", "capture.note"];
  const row = [...rowValues(), "flood", "unused"];
  const mapped = mapCsvSample(headers, row);

  assert.deepEqual(Object.keys(mapped.values), features.map((feature) => feature.name));
  assert.equal(mapped.values["mqtt.conack.flags"], "0x00000000");
  assert.equal(mapped.valueKinds["mqtt.conack.flags"], "string");
  assert.equal(mapped.values["mqtt.conflags"], "0");
  assert.equal(mapped.valueKinds["mqtt.conflags"], "number");
  assert.equal(mapped.values["mqtt.msg"], "24746f706963");
  assert.equal(mapped.valueKinds["mqtt.msg"], "string");
  assert.equal(mapped.groundTruth, "flood");
  assert.deepEqual(mapped.missingFeatures, []);
  assert.deepEqual(mapped.invalidFeatures, []);
});

test("does not infer a label without one unambiguous recognized label column", () => {
  const headers = features.map((feature) => feature.name);
  assert.equal(mapCsvSample(headers, rowValues()).groundTruth, "Unknown");
  assert.equal(
    mapCsvSample([...headers, "class", "label"], [...rowValues(), "flood", "dos"]).groundTruth,
    "Unknown",
  );
});

test("tracks blank source values while applying the documented preprocessing fill", () => {
  const headers = features.map((feature) => feature.name);
  const row = rowValues();
  const index = headers.indexOf("mqtt.msg");
  row[index] = "";
  const mapped = mapCsvSample(headers, row);

  assert.equal(mapped.values["mqtt.msg"], "0");
  assert.deepEqual(mapped.missingFeatures, ["mqtt.msg"]);
  assert.deepEqual(mapped.imputedFeatures, ["mqtt.msg"]);
});

test("maps actual bruteforce rows with aligned columns and explicit preprocessing fills", async () => {
  const file = await openAsBlob(join(csvDirectory, "bruteforce.csv"));
  const first = await readCsvSample(file, 0);
  const tenth = await readCsvSample(file, 9);

  assert.equal(first.headers.length, 60);
  assert.equal(first.row.length, first.headers.length);
  assert.equal(tenth.row.length, tenth.headers.length);
  assert.deepEqual(
    features.map((feature) => first.headers.includes(feature.name)),
    features.map(() => true),
  );
  assert.equal(first.row[first.headers.indexOf("tcp.flags")], "0x00000002");
  assert.equal(first.row[first.headers.indexOf("frame.len")], "78");
  assert.equal(first.row[first.headers.indexOf("mqtt.msg")], "");
  assert.equal(tenth.row[tenth.headers.indexOf("tcp.flags")], "0x00000010");

  for (const sample of [first, tenth]) {
    const mapped = mapCsvSample(sample.headers, sample.row);
    assert.equal(mapped.values["mqtt.msg"], "0");
    assert.equal(mapped.valueKinds["mqtt.msg"], "number");
    assert.ok(mapped.imputedFeatures.includes("mqtt.msg"));
    assert.deepEqual(mapped.missingFeatures, mapped.imputedFeatures);
    assert.deepEqual(mapped.invalidFeatures, []);
    assert.equal(mapped.groundTruth, "Unknown");
  }
});

test("preserves present MQTT data in an actual flood row while applying explicit fills only to blanks", async () => {
  const file = await openAsBlob(join(csvDirectory, "flood.csv"));
  const sample = await readCsvSample(file, 9);
  const mapped = mapCsvSample(sample.headers, sample.row);

  assert.equal(sample.row[sample.headers.indexOf("mqtt.hdrflags")], "0x00000030");
  assert.equal(mapped.values["mqtt.hdrflags"], "0x00000030");
  assert.equal(mapped.values["mqtt.len"], "16");
  assert.equal(mapped.values["mqtt.msg"], "2d3432");
  assert.ok(mapped.imputedFeatures.includes("mqtt.conflags"));
  assert.deepEqual(mapped.missingFeatures, mapped.imputedFeatures);
});

test("keeps and reports malformed numeric values for correction in the form", () => {
  const headers = features.map((feature) => feature.name);
  const row = rowValues();
  row[headers.indexOf("tcp.len")] = "1.5";
  row[headers.indexOf("mqtt.msgid")] = "not-a-number";
  const mapped = mapCsvSample(headers, row);

  assert.equal(mapped.values["tcp.len"], "1.5");
  assert.deepEqual(mapped.invalidFeatures, ["tcp.len", "mqtt.msgid"]);
});

test("rejects CSVs missing required columns and malformed selected rows", () => {
  assert.throws(() => mapCsvSample(["tcp.flags"], ["0x00000002"]), /missing required model features/);
  const file = new File(["a,b\n1,2,3\n"], "bad.csv", { type: "text/csv" });
  return assert.rejects(readCsvSample(file, 0), /expected 2 columns/);
});

test("reads only the requested data row while handling escaped quotes, commas, and newlines", async () => {
  const file = new File([
    "id,note\r\n1,\"first, line\"\r\n2,\"escaped \"\"quote\"\"\nand newline\"\r\n",
  ], "quoted.csv", { type: "text/csv" });
  const sample = await readCsvSample(file, 1);

  assert.equal(sample.rowNumber, 2);
  assert.deepEqual(sample.headers, ["id", "note"]);
  assert.deepEqual(sample.row, ["2", "escaped \"quote\"\nand newline"]);
});

test("rejects nonexistent rows and invalid text after a closing quote", async () => {
  const shortFile = new File(["a,b\n1,2\n"], "short.csv", { type: "text/csv" });
  await assert.rejects(readCsvSample(shortFile, 2), /Row 3 does not exist/);

  const malformedFile = new File(["a,b\n\"value\"tail,2\n"], "malformed.csv", { type: "text/csv" });
  await assert.rejects(readCsvSample(malformedFile, 0), /characters after a closing quote/);
});
