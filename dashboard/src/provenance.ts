/**
 * Dataset-level provenance for the six class files.
 *
 * Verified against `models/rf_baseline_seed7/20261015_151127/dataset_manifest.json`
 * (file, label, rows, sha256) and the folder layout documented in
 * `recovery/mqqset_original/Data/README.md`. The mapping is dataset-level only.
 */

export type DatasetProvenance = {
  fileName: string;
  category: string;
  rows: number;
  note: string;
};

/**
 * Shown wherever a dataset category is displayed next to a record. The category
 * describes the file the row came from, never the individual row.
 */
export const datasetCategoryCaution =
  "This category describes the source dataset. It is not an independently verified label for every individual record.";

export const notIdentified = "Not identified";

const sources: DatasetProvenance[] = [
  {
    fileName: "legitimate_1w.csv",
    category: "legitimate",
    rows: 11_915_716,
    note: "Legitimate MQTT traffic recorded for the dataset.",
  },
  {
    fileName: "slowite.csv",
    category: "slowite",
    rows: 9_202,
    note: "SlowITe denial-of-service capture.",
  },
  {
    fileName: "malaria.csv",
    category: "dos",
    rows: 130_223,
    note: "Malaria denial-of-service capture.",
  },
  {
    fileName: "malformed.csv",
    category: "malformed",
    rows: 10_924,
    note: "Malformed MQTT payload capture.",
  },
  {
    fileName: "flood.csv",
    category: "flood",
    rows: 613,
    note: "MQTT flooding capture.",
  },
  {
    fileName: "bruteforce.csv",
    category: "bruteforce",
    rows: 14_501,
    note: "MQTT credential bruteforce capture.",
  },
];

const byName = new Map(sources.map((entry) => [entry.fileName.toLowerCase(), entry]));

/** The documented dataset files, for the category and about pages. */
export const datasetSources: readonly DatasetProvenance[] = sources;

/** Base name only: uploads carry a display name, not a path. */
export function baseFileName(fileName: string): string {
  const normalised = fileName.replace(/\\/g, "/");
  const base = normalised.slice(normalised.lastIndexOf("/") + 1).trim();
  return base || fileName.trim();
}

/** Look up the documented category for a file name; never guesses. */
export function datasetProvenance(fileName: string | null | undefined): DatasetProvenance | null {
  if (!fileName) return null;
  return byName.get(baseFileName(fileName).toLowerCase()) ?? null;
}

/** Short category label for a table cell, or the documented fallback. */
export function datasetCategory(fileName: string | null | undefined): string {
  return datasetProvenance(fileName)?.category ?? notIdentified;
}

/**
 * True when a file carries a category for the whole file. Derived split files
 * such as `train70.csv` or `test30_reduced.csv` mix classes and are therefore
 * reported as not identified instead of being attributed to one class.
 */
export function hasDatasetCategory(fileName: string | null | undefined): boolean {
  return datasetProvenance(fileName) !== null;
}
