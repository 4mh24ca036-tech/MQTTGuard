/**
 * Turn text form values into the JSON body `/predict` expects.
 *
 * Type handling comes from the saved schema in `modelMetadata.ts`:
 *  - features whose vocabulary is numeric are sent as JSON numbers;
 *  - features whose vocabulary contains strings are sent as strings, and only
 *    an exact saved category is accepted;
 *  - a blank cell becomes the saved missing-value placeholder (0) that the
 *    frozen preprocessing itself applies to a missing value — never a value of
 *    our own choosing, and always reported back to the user.
 *
 * Nothing is guessed: a value the saved vocabulary cannot hold is returned as a
 * problem instead of being coerced into a neighbouring category.
 */

import { features } from "./modelMetadata.ts";
import type { JsonScalar, ModelFeature } from "./modelMetadata.ts";

export type ValueKind = "number" | "string";

export type PayloadResult =
  | { ok: true; features: Record<string, JsonScalar>; imputed: string[] }
  | { ok: false; reason: string; feature: string | null };

const decimalNumber = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;

/** Strict decimal parse: hex text and mixed values are not numbers. */
export function parseDecimal(text: string): number | null {
  return decimalNumber.test(text.trim()) ? Number(text.trim()) : null;
}

function numericCategories(feature: ModelFeature): number[] | null {
  if (!feature.knownValues) return null;
  if (!feature.knownValues.every((value) => typeof value === "number")) return null;
  return feature.knownValues as number[];
}

type Resolved = { value: JsonScalar } | { problem: string };

function resolve(feature: ModelFeature, raw: string, kind: ValueKind): Resolved {
  if (kind === "string") {
    if (feature.knownValues && !feature.knownValues.some((value) => value === raw)) {
      return { problem: `${feature.name} must be one of the saved categories: ${feature.knownValues.join(", ")}.` };
    }
    return { value: raw };
  }

  const parsed = parseDecimal(raw);
  if (parsed === null || !Number.isFinite(parsed)) {
    return { problem: `${feature.name} must be a number; "${raw}" is not numeric.` };
  }
  if (feature.numericKind === "integer" && !Number.isInteger(parsed)) {
    return { problem: `${feature.name} must be a whole number; "${raw}" is not.` };
  }
  const allowed = numericCategories(feature);
  if (allowed && !allowed.some((value) => value === parsed)) {
    return { problem: `${feature.name} must be one of the saved categories: ${allowed.join(", ")}.` };
  }
  return { value: parsed };
}

/**
 * Mixed features hold both numbers and hex/text categories. An explicit choice
 * from the form wins; otherwise an exact saved string category is kept as text
 * and anything else numeric is sent as a number.
 */
function resolveKind(
  feature: ModelFeature,
  raw: string,
  kinds: Record<string, ValueKind>,
): ValueKind {
  if (feature.inputKind !== "mixed") return feature.inputKind;
  const chosen = kinds[feature.name];
  if (chosen) return chosen;
  if (feature.knownValues?.some((value) => typeof value === "string" && value === raw)) {
    return "string";
  }
  return parseDecimal(raw) === null ? "string" : "number";
}

export function buildPayload(
  text: Record<string, string | undefined>,
  kinds: Record<string, ValueKind>,
): PayloadResult {
  const values: Record<string, JsonScalar> = {};
  const imputed: string[] = [];

  for (const feature of features) {
    const raw = (text[feature.name] ?? "").trim();
    const kind = resolveKind(feature, raw, kinds);

    if (raw === "") {
      if (feature.missingFillValue === undefined) {
        return {
          ok: false,
          reason: `${feature.name} is blank and the saved vocabulary has no empty value; the model cannot classify this row.`,
          feature: feature.name,
        };
      }
      values[feature.name] = feature.missingFillValue;
      imputed.push(feature.name);
      continue;
    }

    const resolved = resolve(feature, raw, kind);
    if ("problem" in resolved) {
      return { ok: false, reason: resolved.problem, feature: feature.name };
    }
    values[feature.name] = resolved.value;
  }

  return { ok: true, features: values, imputed };
}

/** The same helper for a CSV row, with value kinds inferred from the text. */
export function buildPayloadFromCsv(values: Record<string, string>): PayloadResult {
  return buildPayload(values, {});
}
