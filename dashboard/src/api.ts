/**
 * Every call to the local FastAPI service lives here.
 *
 * The request and response shapes of `/health`, `/predict` and `/predict/batch`
 * are unchanged; this module only centralises the calls so the browser, the
 * sample path and the upload path cannot drift apart.
 */

import type { JsonScalar } from "./modelMetadata.ts";
import type { BatchSummary } from "./records.ts";

export type ClassMetric = {
  name: string;
  precision: number;
  recall: number;
  f1: number;
  support: number;
};

export type Evaluation = {
  source: string;
  evaluation: string;
  accuracy: number;
  macro_f1: number;
  balanced_accuracy: number;
  classes: ClassMetric[];
  confusion_matrix: { labels: string[]; rows: number[][] };
};

export type ApiSample = Evaluation & {
  sampled_rows: number;
  successful_predictions: number;
  invalid_records: number;
  api_errors: number;
  warning: string;
};

export type Health = {
  connected: boolean;
  modelLoaded: boolean;
  checkedAt: Date | null;
  error?: string;
};

export async function fetchHealth(): Promise<Health> {
  try {
    const response = await fetch("/health", { cache: "no-store" });
    const body = (await response.json()) as {
      status?: string;
      model_loaded?: boolean;
      detail?: string;
    };
    if (!response.ok) {
      throw new Error(body.detail ?? `Health request failed (${response.status})`);
    }
    return {
      connected: true,
      modelLoaded: body.model_loaded === true,
      checkedAt: new Date(),
    };
  } catch (error) {
    return {
      connected: false,
      modelLoaded: false,
      checkedAt: new Date(),
      error: error instanceof Error ? error.message : "Could not reach the API.",
    };
  }
}

export async function loadEvaluation(): Promise<{ baseline: Evaluation; apiSample: ApiSample }> {
  const [baselineResponse, sampleResponse] = await Promise.all([
    fetch("/data/baseline.json"),
    fetch("/data/api-sample.json"),
  ]);
  if (!baselineResponse.ok) throw new Error("Could not load saved baseline results.");
  if (!sampleResponse.ok) throw new Error("Could not load the saved API sample results.");
  const baseline = (await baselineResponse.json()) as Evaluation;
  const apiSample = (await sampleResponse.json()) as ApiSample;
  return { baseline, apiSample };
}

async function readJson<T>(response: Response, failure: string): Promise<T> {
  const text = await response.text();
  let body: T & { detail?: string };
  try {
    body = JSON.parse(text) as T & { detail?: string };
  } catch {
    throw new Error(`${failure} returned an unreadable response (${response.status}).`);
  }
  if (!response.ok) {
    throw new Error(body.detail ?? `${failure} failed (${response.status}).`);
  }
  return body;
}

/** `POST /predict` — unchanged contract: one object of 33 named feature values. */
export async function predictSingle(
  values: Record<string, JsonScalar>,
): Promise<{ prediction: string; classId: number }> {
  const response = await fetch("/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ features: values }),
  });
  const body = await readJson<{ prediction?: string; class_id?: number }>(response, "Prediction API");
  if (typeof body.prediction !== "string" || typeof body.class_id !== "number") {
    throw new Error("The API response did not contain a prediction and class ID.");
  }
  return { prediction: body.prediction, classId: body.class_id };
}

/** `POST /predict/batch` — unchanged contract: raw `text/csv` body. */
export async function analyseBatchFile(file: File): Promise<BatchSummary> {
  const response = await fetch(`/predict/batch?file_name=${encodeURIComponent(file.name)}`, {
    method: "POST",
    headers: { "Content-Type": "text/csv" },
    body: file,
  });
  return readJson<BatchSummary>(response, "Batch API");
}
