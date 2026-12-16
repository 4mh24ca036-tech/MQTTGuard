/**
 * One result model for every input method.
 *
 * A sample row, a hand-entered row and an uploaded file all produce the same
 * `AnalysisRun`, so the summary, the detailed table and the downloaded CSV are
 * identical in shape and every uploaded record is accounted for exactly once:
 * `classified + notEligible + rejected + errors === totalRecords`.
 *
 * Model output, MQTT eligibility and the user-facing interpretation are kept in
 * separate fields on purpose. A `not_eligible` record still carries the model
 * prediction for technical review, but its status and explanation say plainly
 * that no MQTT classification was possible.
 */

import type { EligibilityStatus } from "./eligibility.ts";
import { eligibilityDetails, eligibilityLabels } from "./eligibility.ts";
import { datasetCategory } from "./provenance.ts";

export type AnalysisStatus = "classified" | "not_eligible" | "rejected" | "error";

export type AnalysisRecord = {
  rowNumber: number;
  /** Dataset-level category from the file name, never a per-row ground truth. */
  datasetCategory: string;
  /** Value of an explicit label column, kept separate from the category. */
  targetLabel: string | null;
  eligibility: EligibilityStatus;
  prediction: string | null;
  classId: number | null;
  status: AnalysisStatus;
  explanation: string;
};

export type AnalysisMethod = "sample" | "upload" | "manual" | "advanced";

export type AnalysisRun = {
  id: string;
  createdAt: string;
  method: AnalysisMethod;
  fileName: string;
  datasetCategory: string;
  records: AnalysisRecord[];
  totalRecords: number;
  classified: number;
  notEligible: number;
  rejected: number;
  errors: number;
  predictionCounts: Record<string, number>;
  normalisedValues: Record<string, number>;
  processingSeconds: number | null;
  recordsTruncated: boolean;
  labelColumn: string | null;
};

/** Shape returned by `POST /predict/batch`, structurally typed on purpose. */
export type BatchRecord = {
  row_number: number;
  dataset_label: string | null;
  status: AnalysisStatus;
  eligibility?: EligibilityStatus;
  eligibility_detail?: string;
  prediction: string | null;
  class_id: number | null;
  rejection_reason: string | null;
};

export type BatchSummary = {
  file_name: string;
  total_records: number;
  classified_records: number;
  rejected_records: number;
  not_eligible_records?: number;
  error_records?: number;
  mqtt_eligible_records?: number;
  prediction_counts: Record<string, number>;
  ineligible_prediction_counts?: Record<string, number>;
  legitimate_records: number;
  suspicious_records: number;
  eligibility_counts?: Record<string, number>;
  normalised_values?: Record<string, number>;
  processing_seconds: number;
  records_per_second: number;
  label_column: string | null;
  chunk_size: number;
  records: BatchRecord[];
  records_truncated: boolean;
  rejected: { row_number: number; reason: string; kind?: string; eligibility?: string }[];
  rejected_truncated: boolean;
};

export function statusLabel(status: AnalysisStatus): string {
  switch (status) {
    case "classified":
      return "Classified";
    case "not_eligible":
      return "Not eligible";
    case "rejected":
      return "Rejected";
    default:
      return "Error";
  }
}

/** Plain-language reason for the status, shown in the table and the export. */
export function explainRecord(record: {
  status: AnalysisStatus;
  eligibility: EligibilityStatus;
  prediction: string | null;
  rejectionReason?: string | null;
}): string {
  const eligibilityText = eligibilityLabels[record.eligibility] ?? eligibilityDetails.undetermined;
  if (record.status === "classified") {
    return `Decoded MQTT message present. The saved model returned "${record.prediction}".`;
  }
  if (record.status === "not_eligible") {
    return `${eligibilityText}. The model returned "${record.prediction}", which is not reported as an MQTT attack classification.`;
  }
  if (record.status === "rejected") {
    return `The saved preprocessing refused this row: ${record.rejectionReason ?? "unsupported value"}`;
  }
  return `Processing error: ${record.rejectionReason ?? "unknown failure"}`;
}

/** True when the four outcome buckets explain every uploaded record. */
export function reconciles(run: AnalysisRun): boolean {
  return run.classified + run.notEligible + run.rejected + run.errors === run.totalRecords;
}

export function runFromBatch(summary: BatchSummary): AnalysisRun {
  const category = datasetCategory(summary.file_name);
  const records: AnalysisRecord[] = summary.records.map((record) => {
    const eligibility = record.eligibility ?? "undetermined";
    return {
      rowNumber: record.row_number,
      datasetCategory: category,
      targetLabel: record.dataset_label,
      eligibility,
      prediction: record.prediction,
      classId: record.class_id,
      status: record.status,
      explanation:
        record.eligibility_detail && record.status === "not_eligible"
          ? `${record.eligibility_detail} The model returned "${record.prediction}", which is not reported as an MQTT attack classification.`
          : explainRecord({
              status: record.status,
              eligibility,
              prediction: record.prediction,
              rejectionReason: record.rejection_reason,
            }),
    };
  });

  return {
    id: `batch-${summary.file_name}-${Date.now()}`,
    createdAt: new Date().toISOString(),
    method: "upload",
    fileName: summary.file_name,
    datasetCategory: category,
    records,
    totalRecords: summary.total_records,
    classified: summary.classified_records,
    notEligible: summary.not_eligible_records ?? 0,
    rejected: summary.rejected_records,
    errors: summary.error_records ?? 0,
    predictionCounts: summary.prediction_counts,
    normalisedValues: summary.normalised_values ?? {},
    processingSeconds: summary.processing_seconds,
    recordsTruncated: summary.records_truncated,
    labelColumn: summary.label_column,
  };
}

export function runFromSingle(options: {
  method: AnalysisMethod;
  fileName: string;
  rowNumber: number;
  datasetCategory: string;
  targetLabel: string | null;
  eligibility: EligibilityStatus;
  prediction: string;
  classId: number;
}): AnalysisRun {
  const status: AnalysisStatus = options.eligibility === "mqtt" ? "classified" : "not_eligible";
  const record: AnalysisRecord = {
    rowNumber: options.rowNumber,
    datasetCategory: options.datasetCategory,
    targetLabel: options.targetLabel,
    eligibility: options.eligibility,
    prediction: options.prediction,
    classId: options.classId,
    status,
    explanation: explainRecord({
      status,
      eligibility: options.eligibility,
      prediction: options.prediction,
    }),
  };
  const counts: Record<string, number> = {};
  if (status === "classified") counts[options.prediction] = 1;

  return {
    id: `${options.method}-${Date.now()}`,
    createdAt: new Date().toISOString(),
    method: options.method,
    fileName: options.fileName,
    datasetCategory: options.datasetCategory,
    records: [record],
    totalRecords: 1,
    classified: status === "classified" ? 1 : 0,
    notEligible: status === "not_eligible" ? 1 : 0,
    rejected: 0,
    errors: 0,
    predictionCounts: counts,
    normalisedValues: {},
    processingSeconds: null,
    recordsTruncated: false,
    labelColumn: null,
  };
}

export function runFromRejected(options: {
  method: AnalysisMethod;
  fileName: string;
  rowNumber: number;
  datasetCategory: string;
  eligibility: EligibilityStatus;
  reason: string;
}): AnalysisRun {
  return {
    id: `${options.method}-${Date.now()}`,
    createdAt: new Date().toISOString(),
    method: options.method,
    fileName: options.fileName,
    datasetCategory: options.datasetCategory,
    records: [
      {
        rowNumber: options.rowNumber,
        datasetCategory: options.datasetCategory,
        targetLabel: null,
        eligibility: options.eligibility,
        prediction: null,
        classId: null,
        status: "rejected",
        explanation: explainRecord({
          status: "rejected",
          eligibility: options.eligibility,
          prediction: null,
          rejectionReason: options.reason,
        }),
      },
    ],
    totalRecords: 1,
    classified: 0,
    notEligible: 0,
    rejected: 1,
    errors: 0,
    predictionCounts: {},
    normalisedValues: {},
    processingSeconds: null,
    recordsTruncated: false,
    labelColumn: null,
  };
}

/** Table rows: the first `limit` records, without changing the run counts. */
export function recordsForTable(run: AnalysisRun, limit = 200): AnalysisRecord[] {
  return run.records.slice(0, limit);
}

export function runFileName(run: AnalysisRun): string {
  const base = run.fileName.replace(/\.csv$/i, "");
  return `${base || "analysis"}-predictions.csv`;
}

function csvCell(value: string): string {
  return /[",\n\r]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

/**
 * Download with the documented columns. Row numbers and eligibility survive the
 * export so a spreadsheet row can be traced back to the uploaded file.
 */
export function buildRunCsv(run: AnalysisRun): string {
  const header = [
    "row_number",
    "dataset_category",
    "target_label",
    "mqtt_eligibility",
    "model_prediction",
    "status",
    "explanation",
  ];
  const lines = [header.join(",")];
  for (const record of run.records) {
    lines.push(
      [
        String(record.rowNumber),
        csvCell(record.datasetCategory),
        csvCell(record.targetLabel ?? ""),
        record.eligibility,
        record.prediction ?? "",
        record.status,
        csvCell(record.explanation),
      ].join(","),
    );
  }
  return `${lines.join("\n")}\n`;
}

export function downloadRun(run: AnalysisRun): void {
  const blob = new Blob([buildRunCsv(run)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = runFileName(run);
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
