import assert from "node:assert/strict";
import test from "node:test";
import { features } from "../src/modelMetadata.ts";
import { guidedFieldNames, guidedSections } from "../src/featureLabels.ts";
import { buildPayload, buildPayloadFromCsv, parseDecimal } from "../src/payload.ts";

const base = { "tcp.flags": "0x00000018" };

test("every saved feature is sent exactly once", () => {
  const result = buildPayload(base, {});
  assert.equal(result.ok, true);
  assert.deepEqual(Object.keys(result.features), features.map((feature) => feature.name));
});

test("a blank cell becomes the saved placeholder and is reported", () => {
  const result = buildPayload(base, {});
  assert.equal(result.ok, true);
  assert.equal(result.features["tcp.len"], 0);
  assert.equal(result.features["mqtt.msgtype"], 0);
  assert.equal(result.imputed.length, 32);
  assert.ok(result.imputed.includes("tcp.len"));
  assert.ok(!result.imputed.includes("tcp.flags"));
});

test("a blank TCP flags value is refused instead of invented", () => {
  const result = buildPayload({}, {});
  assert.equal(result.ok, false);
  assert.equal(result.feature, "tcp.flags");
  assert.match(result.reason, /tcp\.flags is blank/);
});

test("a decimal that is not a saved category is refused with the feature name", () => {
  const result = buildPayload({ ...base, "tcp.flags": "18" }, {});
  assert.equal(result.ok, false);
  assert.equal(result.feature, "tcp.flags");
  assert.match(result.reason, /saved categories: 0x00000002/);
});

test("numeric-looking categoricals keep their saved type", () => {
  const result = buildPayload(
    { ...base, "mqtt.conflags": "0x00000002", "mqtt.conack.flags": "0x00000000", "mqtt.protoname": "MQTT" },
    {},
  );
  assert.equal(result.ok, true);
  assert.equal(result.features["mqtt.conflags"], "0x00000002");
  assert.equal(result.features["mqtt.conack.flags"], "0x00000000");
  assert.equal(result.features["mqtt.protoname"], "MQTT");
});

test("a plain zero stays a number", () => {
  const result = buildPayload({ ...base, "mqtt.conflags": "0", "mqtt.msg": "0" }, {});
  assert.equal(result.ok, true);
  assert.equal(result.features["mqtt.conflags"], 0);
  assert.equal(result.features["mqtt.msg"], 0);
});

test("an unsupported enum value lists what the saved model can hold", () => {
  const result = buildPayload({ ...base, "mqtt.msgtype": "7" }, {});
  assert.equal(result.ok, false);
  assert.equal(result.feature, "mqtt.msgtype");
  assert.match(result.reason, /0, 1, 2, 3, 4, 5, 8, 9, 12, 13, 14/);
});

test("float text is accepted where the vocabulary holds numbers", () => {
  const result = buildPayload({ ...base, "tcp.time_delta": "0.000300000" }, {});
  assert.equal(result.ok, true);
  assert.equal(result.features["tcp.time_delta"], 0.0003);
});

test("a fractional value in an integer feature is refused", () => {
  const result = buildPayload({ ...base, "tcp.len": "12.5" }, {});
  assert.equal(result.ok, false);
  assert.match(result.reason, /whole number/);
});

test("hex payload text stays text", () => {
  const result = buildPayload({ ...base, "mqtt.msg": "24746f706963" }, {});
  assert.equal(result.ok, true);
  assert.equal(result.features["mqtt.msg"], "24746f706963");
});

test("the CSV helper agrees with the typed helper", () => {
  const typed = buildPayload(base, {});
  const fromCsv = buildPayloadFromCsv(base);
  assert.equal(fromCsv.ok, true);
  assert.deepEqual(fromCsv.features, typed.features);
});

test("strict decimal parsing is not fooled by hex or text", () => {
  assert.equal(parseDecimal("0x00000010"), null);
  assert.equal(parseDecimal("MQTT"), null);
  assert.equal(parseDecimal(""), null);
  assert.equal(parseDecimal("1e-3"), 0.001);
  assert.equal(parseDecimal("-0.5"), -0.5);
});

test("the guided form covers the model exactly once", () => {
  assert.equal(guidedFieldNames.length, 33);
  assert.equal(new Set(guidedFieldNames).size, 33);
  assert.deepEqual(guidedFieldNames.slice().sort(), features.map((feature) => feature.name).sort());
  assert.equal(guidedSections.length, 4);
});
