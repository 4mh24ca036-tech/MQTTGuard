/**
 * Class catalogue and the measured eligibility insight.
 *
 * The plain-language descriptions explain what each dataset class contains.
 * `recallAll` is the saved held-out recall from
 * `models/rf_baseline_seed7/20261015_151127/classification_report.json`, which is
 * also what `public/data/baseline.json` exposes. `recallMqtt`, `testRows` and
 * `testMqttRows` come from
 * `experiments/submission/eligibility_recall_measurement.py`, which joins the
 * saved split indices back to the class CSVs without retraining anything.
 */

export type CategoryInfo = {
  key: string;
  name: string;
  tone: string;
  summary: string;
  whatItMeans: string;
  /** Held-out recall over every row of the class, from the saved baseline. */
  recallAll: number;
  /** Held-out recall over the rows that contain a decoded MQTT message. */
  recallMqtt?: number;
  /** Rows of that class in the held-out split, and how many carry a payload. */
  testRows?: number;
  testMqttRows?: number;
};

export const categories: CategoryInfo[] = [
  {
    key: "legitimate",
    name: "Legitimate",
    tone: "green",
    summary: "Normal MQTT traffic.",
    whatItMeans:
      "Clients connect, subscribe and publish the way the broker expects. This class comes from the dataset's legitimate capture and is by far the largest one.",
    recallAll: 0.99996,
  },
  {
    key: "bruteforce",
    name: "Bruteforce",
    tone: "orange",
    summary: "Repeated login attempts against the broker.",
    whatItMeans:
      "A client keeps trying usernames or passwords it does not know. In packet terms the capture is dominated by CONNECT packets and repeated connection attempts.",
    recallAll: 0.8174,
    recallMqtt: 0.9922,
    testRows: 4342,
    testMqttRows: 892,
  },
  {
    key: "dos",
    name: "DoS",
    tone: "red",
    summary: "Denial of service by exhausting the broker.",
    whatItMeans:
      "The attacker tries to make the broker unusable. The Malaria capture behind this class sends a high rate of connection requests.",
    recallAll: 0.7867,
    recallMqtt: 0.9998,
    testRows: 38984,
    testMqttRows: 27822,
  },
  {
    key: "flood",
    name: "Flood",
    tone: "purple",
    summary: "A very high volume of MQTT traffic.",
    whatItMeans:
      "Many MQTT messages arrive in a short time, far faster than a normal client publishes. The aim is to overload the broker or its network link.",
    recallAll: 0.453,
    recallMqtt: 0.988,
    testRows: 181,
    testMqttRows: 83,
  },
  {
    key: "malformed",
    name: "Malformed",
    tone: "amber",
    summary: "MQTT packets that break the protocol.",
    whatItMeans:
      "The packets have an invalid or inconsistent structure. A broker that does not validate its input carefully can crash or behave unpredictably.",
    recallAll: 0.594,
    recallMqtt: 0.981,
    testRows: 3205,
    testMqttRows: 1083,
  },
  {
    key: "slowite",
    name: "Slowite",
    tone: "blue",
    summary: "A slow denial of service.",
    whatItMeans:
      "Connections are opened and then held, so broker resources stay busy without a high packet rate. This class is the only capture that also contains TCP payload without a decoded MQTT message.",
    recallAll: 0.62,
    recallMqtt: 0.968,
    testRows: 2734,
    testMqttRows: 649,
  },
];

const byKey = new Map(categories.map((category) => [category.key, category]));

export function classLabel(key: string): string {
  return byKey.get(key)?.name ?? key;
}

export function classTone(key: string): string {
  return byKey.get(key)?.tone ?? "blue";
}

export function categoryInfo(key: string): CategoryInfo | null {
  return byKey.get(key) ?? null;
}

/**
 * Headline model metrics, saved in `models/.../metrics.json` and exposed through
 * `public/data/baseline.json`. Repeated here only for the static overview copy.
 */
export const baselineHeadline = {
  accuracy: 0.9968,
  weightedF1: 0.9966,
  macroF1: 0.7764,
  balancedAccuracy: 0.7118,
  legitimateShare: 0.986,
  testRows: 3_624_354,
};

/** Measured split of the held-out rows behind the recall difference. */
export const eligibilityInsight = {
  statement:
    "Most missed attack rows are packets with no MQTT message at all. When a decoded MQTT message is present, the saved model recalls these classes at 96.8% or better.",
  rows: categories.filter((category) => category.recallMqtt !== undefined),
};
