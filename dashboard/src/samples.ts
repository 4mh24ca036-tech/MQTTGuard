/**
 * Verified sample rows copied verbatim from the original class CSVs.
 *
 * Each `values` object is the exact CSV cell text for the 33 model features, and
 * each `modelPrediction` was produced by the saved pipeline through
 * `POST /predict/batch` on the same row (see the report for the reproduction
 * commands). Rows 1-3 contain a decoded MQTT message. Row 4 is included on
 * purpose as a TCP-only segment, to show what the tool reports when a row cannot
 * support an MQTT-specific classification.
 */

export type SampleRow = {
  id: string;
  title: string;
  description: string;
  fileName: string;
  rowNumber: number;
  datasetCategory: string;
  /** Model output for the saved pipeline on this exact row. */
  modelPrediction: string;
  /** False for the demonstration row that carries no MQTT message. */
  mqttBearing: boolean;
  values: Record<string, string>;
};

const bruteforceRow4: Record<string, string> = {
  "tcp.flags": "0x00000018",
  "tcp.time_delta": "0.000300000",
  "tcp.len": "14",
  "mqtt.conack.flags": "",
  "mqtt.conack.flags.reserved": "",
  "mqtt.conack.flags.sp": "",
  "mqtt.conack.val": "",
  "mqtt.conflag.cleansess": "1",
  "mqtt.conflag.passwd": "0",
  "mqtt.conflag.qos": "0",
  "mqtt.conflag.reserved": "0",
  "mqtt.conflag.retain": "0",
  "mqtt.conflag.uname": "0",
  "mqtt.conflag.willflag": "0",
  "mqtt.conflags": "0x00000002",
  "mqtt.dupflag": "",
  "mqtt.hdrflags": "0x00000010",
  "mqtt.kalive": "60",
  "mqtt.len": "12",
  "mqtt.msg": "",
  "mqtt.msgid": "",
  "mqtt.msgtype": "1",
  "mqtt.proto_len": "4",
  "mqtt.protoname": "MQTT",
  "mqtt.qos": "",
  "mqtt.retain": "",
  "mqtt.sub.qos": "",
  "mqtt.suback.qos": "",
  "mqtt.ver": "4",
  "mqtt.willmsg": "",
  "mqtt.willmsg_len": "",
  "mqtt.willtopic": "",
  "mqtt.willtopic_len": "",
};

const floodRow4: Record<string, string> = {
  ...bruteforceRow4,
  "tcp.time_delta": "0.005738000",
  "tcp.len": "37",
  "mqtt.len": "35",
};

const malariaRow21: Record<string, string> = {
  ...bruteforceRow4,
  "tcp.time_delta": "0.000426000",
  "tcp.len": "50",
  "mqtt.len": "48",
};

const bruteforceRow100: Record<string, string> = {
  "tcp.flags": "0x00000011",
  "tcp.time_delta": "0.000101000",
  "tcp.len": "0",
  "mqtt.conack.flags": "",
  "mqtt.conack.flags.reserved": "",
  "mqtt.conack.flags.sp": "",
  "mqtt.conack.val": "",
  "mqtt.conflag.cleansess": "",
  "mqtt.conflag.passwd": "",
  "mqtt.conflag.qos": "",
  "mqtt.conflag.reserved": "",
  "mqtt.conflag.retain": "",
  "mqtt.conflag.uname": "",
  "mqtt.conflag.willflag": "",
  "mqtt.conflags": "",
  "mqtt.dupflag": "",
  "mqtt.hdrflags": "",
  "mqtt.kalive": "",
  "mqtt.len": "",
  "mqtt.msg": "",
  "mqtt.msgid": "",
  "mqtt.msgtype": "",
  "mqtt.proto_len": "",
  "mqtt.protoname": "",
  "mqtt.qos": "",
  "mqtt.retain": "",
  "mqtt.sub.qos": "",
  "mqtt.suback.qos": "",
  "mqtt.ver": "",
  "mqtt.willmsg": "",
  "mqtt.willmsg_len": "",
  "mqtt.willtopic": "",
  "mqtt.willtopic_len": "",
};

export const sampleRows: SampleRow[] = [
  {
    id: "bruteforce-4",
    title: "Bruteforce connection attempt",
    description: "A CONNECT packet from the bruteforce capture (MQTT message type 1).",
    fileName: "bruteforce.csv",
    rowNumber: 4,
    datasetCategory: "bruteforce",
    modelPrediction: "bruteforce",
    mqttBearing: true,
    values: bruteforceRow4,
  },
  {
    id: "flood-4",
    title: "Flooding connection attempt",
    description: "A CONNECT packet from the flood capture (MQTT message type 1).",
    fileName: "flood.csv",
    rowNumber: 4,
    datasetCategory: "flood",
    modelPrediction: "flood",
    mqttBearing: true,
    values: floodRow4,
  },
  {
    id: "malaria-21",
    title: "Denial-of-service connection attempt",
    description: "A CONNECT packet from the Malaria DoS capture (MQTT message type 1).",
    fileName: "malaria.csv",
    rowNumber: 21,
    datasetCategory: "dos",
    modelPrediction: "dos",
    mqttBearing: true,
    values: malariaRow21,
  },
  {
    id: "bruteforce-100",
    title: "TCP segment with no MQTT message",
    description:
      "A bare TCP segment (tcp.len = 0) from the bruteforce capture. Shown to demonstrate that the tool reports it as not eligible instead of calling it an MQTT attack.",
    fileName: "bruteforce.csv",
    rowNumber: 100,
    datasetCategory: "bruteforce",
    modelPrediction: "bruteforce",
    mqttBearing: false,
    values: bruteforceRow100,
  },
];

export const mqttBearingSamples = sampleRows.filter((sample) => sample.mqttBearing);
