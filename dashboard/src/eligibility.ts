/**
 * Browser-side mirror of the backend packet-eligibility rules.
 *
 * The backend decides eligibility for every batch record. The single-row and
 * sample paths need the same verdict before a request is sent, so the rules are
 * repeated here in the smallest possible form. Both implementations are asserted
 * against `backend/tests/fixtures/eligibility_cases.json`, which keeps them from
 * drifting apart.
 *
 * Rules (measured on the six original class CSVs):
 *  - `tcp.len === 0` never co-occurs with a decoded MQTT field in that data;
 *  - `mqtt.msgtype` is present exactly when tshark decoded an MQTT PDU;
 *  - `slowite.csv` is the only class file with TCP payload and no MQTT layer.
 */

export type EligibilityStatus =
  | "mqtt"
  | "no_payload"
  | "payload_without_mqtt"
  | "invalid_mqtt"
  | "undetermined";

export const eligibilityStatuses: EligibilityStatus[] = [
  "mqtt",
  "no_payload",
  "payload_without_mqtt",
  "invalid_mqtt",
  "undetermined",
];

/** The MQTT fields of the saved 33-feature schema. */
export const mqttFeatures: string[] = [
  "mqtt.conack.flags",
  "mqtt.conack.flags.reserved",
  "mqtt.conack.flags.sp",
  "mqtt.conack.val",
  "mqtt.conflag.cleansess",
  "mqtt.conflag.passwd",
  "mqtt.conflag.qos",
  "mqtt.conflag.reserved",
  "mqtt.conflag.retain",
  "mqtt.conflag.uname",
  "mqtt.conflag.willflag",
  "mqtt.conflags",
  "mqtt.dupflag",
  "mqtt.hdrflags",
  "mqtt.kalive",
  "mqtt.len",
  "mqtt.msg",
  "mqtt.msgid",
  "mqtt.msgtype",
  "mqtt.proto_len",
  "mqtt.protoname",
  "mqtt.qos",
  "mqtt.retain",
  "mqtt.sub.qos",
  "mqtt.suback.qos",
  "mqtt.ver",
  "mqtt.willmsg",
  "mqtt.willmsg_len",
  "mqtt.willtopic",
  "mqtt.willtopic_len",
];

/** Statuses that must never be presented as an MQTT attack classification. */
export const notEligibleStatuses: EligibilityStatus[] = [
  "no_payload",
  "payload_without_mqtt",
  "invalid_mqtt",
];

export const eligibilityLabels: Record<EligibilityStatus, string> = {
  mqtt: "MQTT message present",
  no_payload: "No TCP payload",
  payload_without_mqtt: "Payload without decoded MQTT",
  invalid_mqtt: "Inconsistent MQTT evidence",
  undetermined: "MQTT eligibility unknown",
};

export const eligibilityDetails: Record<EligibilityStatus, string> = {
  mqtt: "The row contains a decoded MQTT message, so the model output is an MQTT-specific classification.",
  no_payload:
    "tcp.len is 0: the segment carries no data, so it cannot contain an MQTT message. The model still returns a class, but it is a TCP-level guess, not an MQTT attack classification.",
  payload_without_mqtt:
    "The segment carries TCP data but no MQTT field was decoded, so MQTT traffic could not be confirmed for this record.",
  invalid_mqtt:
    "tcp.len is 0, yet MQTT fields are present. Such a row cannot be a complete MQTT message, so no MQTT-specific result is reported.",
  undetermined:
    "MQTT eligibility cannot be determined for this row, so the model output is reported without an MQTT-specific interpretation.",
};

export type Eligibility = {
  status: EligibilityStatus;
  eligible: boolean;
  label: string;
  detail: string;
};

export type FeatureValue = string | number | boolean | null | undefined;

const decimal = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/;

/** Strict decimal parse; anything else (hex, hex-looking text) is not a number. */
export function strictNumber(value: string): number | null {
  return decimal.test(value.trim()) ? Number(value.trim()) : null;
}

/** True when a field holds an observed, non-empty, non-zero value. */
export function isSignal(value: FeatureValue): boolean {
  if (value === null || value === undefined) return false;
  if (typeof value === "boolean") return true;
  if (typeof value === "number") return !Number.isNaN(value) && value !== 0;
  const text = String(value).trim();
  if (text === "") return false;
  const parsed = strictNumber(text);
  return parsed === null ? true : parsed !== 0;
}

function toNumber(value: FeatureValue): number | null {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isNaN(value) ? null : value;
  return strictNumber(String(value));
}

export function assessEligibility(values: Record<string, FeatureValue>): Eligibility {
  const make = (status: EligibilityStatus, detail?: string): Eligibility => ({
    status,
    eligible: !notEligibleStatuses.includes(status),
    label: eligibilityLabels[status],
    detail: detail ?? eligibilityDetails[status],
  });

  if (!("tcp.len" in values)) {
    return make(
      "undetermined",
      "This record does not include tcp.len, so MQTT eligibility is unknown.",
    );
  }

  const tcpLength = toNumber(values["tcp.len"]);
  const signals = mqttFeatures.filter((name) => isSignal(values[name]));

  if (tcpLength === null) return make("undetermined");
  if (tcpLength === 0) return make(signals.length ? "invalid_mqtt" : "no_payload");
  if (!signals.length) return make("payload_without_mqtt");

  const msgtype = toNumber(values["mqtt.msgtype"]);
  return make(
    "mqtt",
    msgtype === null
      ? eligibilityDetails.mqtt
      : `The row contains a decoded MQTT message (type ${Math.trunc(msgtype)}). The model output is an MQTT-specific classification.`,
  );
}

export function eligibilityTone(status: EligibilityStatus): string {
  switch (status) {
    case "mqtt":
      return "green";
    case "no_payload":
    case "payload_without_mqtt":
      return "amber";
    case "invalid_mqtt":
      return "red";
    default:
      return "neutral";
  }
}

export function eligibilityToneForEligible(eligible: boolean): "green" | "amber" {
  return eligible ? "green" : "amber";
}
