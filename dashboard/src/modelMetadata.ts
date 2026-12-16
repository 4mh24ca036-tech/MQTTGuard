export type JsonScalar = string | number | boolean | null;
export type FeatureInputKind = "number" | "string" | "mixed";

export const classIds: Record<string, number> = {
  bruteforce: 0,
  dos: 1,
  flood: 2,
  legitimate: 3,
  malformed: 4,
  slowite: 5,
};

export interface ModelFeature {
  name: string;
  inputKind: FeatureInputKind;
  numericKind?: "integer" | "number";
  categoryCount: number;
  missingFillValue?: JsonScalar;
  knownValues?: JsonScalar[];
  examples: JsonScalar[];
}

// Derived from the saved features.json and preprocessing.joblib category
// vocabulary; knownValues are included for low-cardinality categories only.
const modelFeatures: ModelFeature[] = [
  { name: "tcp.flags", inputKind: "string", categoryCount: 8, knownValues: ["0x00000002", "0x00000004", "0x00000010", "0x00000011", "0x00000012", "0x00000014", "0x00000018", "0x00000019"], examples: ["0x00000002", "0x00000004"] },
  { name: "tcp.time_delta", inputKind: "number", numericKind: "number", categoryCount: 23393, examples: [-0.000002, 0, 0.000001, 0.000002] },
  { name: "tcp.len", inputKind: "number", numericKind: "integer", categoryCount: 773, examples: [0, 1, 2, 3] },
  { name: "mqtt.conack.flags", inputKind: "mixed", numericKind: "integer", categoryCount: 2, knownValues: [0, "0x00000000"], examples: [0, "0x00000000"] },
  { name: "mqtt.conack.flags.reserved", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conack.flags.sp", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conack.val", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 5], examples: [0, 5] },
  { name: "mqtt.conflag.cleansess", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.conflag.passwd", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.conflag.qos", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conflag.reserved", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conflag.retain", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conflag.uname", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.conflag.willflag", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.conflags", inputKind: "mixed", numericKind: "integer", categoryCount: 4, knownValues: [0, "0x00000002", "0x00000082", "0x000000c2"], examples: [0, "0x00000002"] },
  { name: "mqtt.dupflag", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.hdrflags", inputKind: "mixed", numericKind: "integer", categoryCount: 14, knownValues: [0, "0x00000010", "0x00000020", "0x00000030", "0x00000031", "0x00000032", "0x0000003a", "0x00000040", "0x00000050", "0x00000082", "0x00000090", "0x000000c0", "0x000000d0", "0x000000e0"], examples: [0, "0x00000010"] },
  { name: "mqtt.kalive", inputKind: "number", numericKind: "number", categoryCount: 7, knownValues: [0, 1, 2, 3, 60, 234, 65535], examples: [0, 1, 60, 65535] },
  { name: "mqtt.len", inputKind: "number", numericKind: "number", categoryCount: 93, examples: [0, 2, 3, 6] },
  { name: "mqtt.msg", inputKind: "mixed", numericKind: "integer", categoryCount: 49962, examples: [0, "24746f706963", "2d31", "2d3130"] },
  { name: "mqtt.msgid", inputKind: "number", numericKind: "number", categoryCount: 9999, examples: [0, 1, 2, 3] },
  { name: "mqtt.msgtype", inputKind: "number", numericKind: "number", categoryCount: 11, knownValues: [0, 1, 2, 3, 4, 5, 8, 9, 12, 13, 14], examples: [0, 1, 2, 3] },
  { name: "mqtt.proto_len", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 4], examples: [0, 4] },
  { name: "mqtt.protoname", inputKind: "mixed", numericKind: "integer", categoryCount: 2, knownValues: [0, "MQTT"], examples: [0, "MQTT"] },
  { name: "mqtt.qos", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.retain", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 1], examples: [0, 1] },
  { name: "mqtt.sub.qos", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.suback.qos", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.ver", inputKind: "number", numericKind: "number", categoryCount: 2, knownValues: [0, 4], examples: [0, 4] },
  { name: "mqtt.willmsg", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.willmsg_len", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.willtopic", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
  { name: "mqtt.willtopic_len", inputKind: "number", numericKind: "number", categoryCount: 1, knownValues: [0], examples: [0] },
];

export const features: ModelFeature[] = modelFeatures.map((feature) =>
  feature.name === "tcp.flags" ? feature : { ...feature, missingFillValue: 0 },
);
