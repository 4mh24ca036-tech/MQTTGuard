import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import {
  assessEligibility,
  eligibilityLabels,
  eligibilityStatuses,
  isSignal,
  mqttFeatures,
  notEligibleStatuses,
  strictNumber,
} from "../src/eligibility.ts";

const here = fileURLToPath(new URL(".", import.meta.url));
const fixture = JSON.parse(
  readFileSync(join(here, "..", "..", "backend", "tests", "fixtures", "eligibility_cases.json"), "utf8"),
);

test("the shared fixture is evaluated identically by the browser mirror", async (t) => {
  for (const item of fixture.cases) {
    await t.test(item.name, () => {
      const verdict = assessEligibility(item.values);
      assert.equal(verdict.status, item.expected);
    });
  }
});

test("every status has a label and only three statuses block a classification", () => {
  assert.deepEqual(eligibilityStatuses, [
    "mqtt",
    "no_payload",
    "payload_without_mqtt",
    "invalid_mqtt",
    "undetermined",
  ]);
  for (const status of eligibilityStatuses) {
    assert.equal(typeof eligibilityLabels[status], "string");
    assert.ok(eligibilityLabels[status].length > 0);
  }
  assert.deepEqual(notEligibleStatuses, ["no_payload", "payload_without_mqtt", "invalid_mqtt"]);
  assert.equal(assessEligibility({ "tcp.len": 12, "mqtt.msgtype": 3 }).eligible, true);
  assert.equal(assessEligibility({ "tcp.len": "n/a" }).eligible, true, "undetermined is reported, not blocked");
  assert.equal(assessEligibility({ "tcp.len": 0 }).eligible, false);
  assert.equal(assessEligibility({ "tcp.len": 0, "mqtt.msgtype": 1 }).eligible, false);
});

test("a zero length segment is explained without reference to a class", () => {
  const verdict = assessEligibility({ "tcp.len": 0 });
  assert.match(verdict.detail, /tcp\.len is 0/);
  assert.match(verdict.detail, /cannot contain an MQTT message/);
});

test("the message type is named only when it is known", () => {
  assert.match(assessEligibility({ "tcp.len": 12, "mqtt.msgtype": 3 }).detail, /type 3/);
  assert.doesNotMatch(assessEligibility({ "tcp.len": 12, "mqtt.protoname": "MQTT" }).detail, /type/);
});

test("strictNumber refuses hex and text but accepts decimals", () => {
  assert.equal(strictNumber("0x00000010"), null);
  assert.equal(strictNumber("MQTT"), null);
  assert.equal(strictNumber("n/a"), null);
  assert.equal(strictNumber(" 0 "), 0);
  assert.equal(strictNumber("0.0"), 0);
  assert.equal(strictNumber("1e3"), 1000);
});

test("fill tokens are not evidence of an MQTT message", () => {
  for (const token of ["0", "0.0", 0, "", null, undefined, "  "]) {
    assert.equal(isSignal(token), false, `${String(token)} must not count as evidence`);
  }
  for (const value of ["MQTT", "0x00000002", 1, 3, true]) {
    assert.equal(isSignal(value), true, `${String(value)} must count as evidence`);
  }
});

test("the MQTT field list is exactly the MQTT half of the saved schema", () => {
  assert.equal(mqttFeatures.length, 30);
  assert.equal(new Set(mqttFeatures).size, 30);
  assert.ok(mqttFeatures.every((name) => name.startsWith("mqtt.")));
});
