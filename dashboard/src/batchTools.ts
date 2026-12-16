import { classIds } from "./modelMetadata.ts";
import type { BatchSummary } from "./records.ts";

export type { AnalysisStatus as BatchStatus, BatchRecord, BatchSummary } from "./records.ts";

export type DistributionBar = { name: string; count: number; percent: number };

export const maximumUploadBytes = 50 * 1024 * 1024;
export const maximumTableRows = 200;
/** Matches the class order of label_mapping.json so tables stay stable. */
export const classOrder: string[] = Object.keys(classIds).sort((left, right) => classIds[left] - classIds[right]);

export function validateCsvFile(file: { name: string; size: number } | null): string | null {
  if (!file) return "Choose a CSV file first.";
  if (!/\.csv$/i.test(file.name)) return "Select a .csv file.";
  if (file.size === 0) return "The selected file is empty.";
  if (file.size > maximumUploadBytes) {
    return `The selected file is ${formatMegabytes(file.size)}; the batch limit is 50 MB.`;
  }
  return null;
}

export function formatMegabytes(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function percentOf(part: number, total: number): number {
  return total > 0 ? (part / total) * 100 : 0;
}

export function formatSeconds(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return "—";
  if (seconds < 1) return `${Math.round(seconds * 1000)} ms`;
  if (seconds < 60) return `${seconds.toFixed(2)} s`;
  const minutes = Math.floor(seconds / 60);
  return `${minutes} min ${Math.round(seconds % 60)} s`;
}

export function formatCount(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

/** Bars for every saved class, in label_mapping order, including zero counts. */
export function classDistribution(summary: BatchSummary): DistributionBar[] {
  return classOrder.map((name) => {
    const count = summary.prediction_counts[name] ?? 0;
    return { name, count, percent: percentOf(count, summary.classified_records) };
  });
}

/** Bars for the five attack classes only; percentages are of suspicious records. */
export function attackDistribution(summary: BatchSummary): DistributionBar[] {
  return classOrder
    .filter((name) => name !== "legitimate")
    .map((name) => {
      const count = summary.prediction_counts[name] ?? 0;
      return { name, count, percent: percentOf(count, summary.suspicious_records) };
    });
}

export function resultsTableRows(summary: BatchSummary, limit = maximumTableRows) {
  return summary.records.slice(0, limit);
}

export function resultFileName(summary: BatchSummary): string {
  const base = summary.file_name.replace(/\.csv$/i, "");
  return `${base || "batch"}-predictions.csv`;
}
