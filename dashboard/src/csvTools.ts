import { features } from "./modelMetadata.ts";

const recognizedLabelColumns = new Set(["label", "class", "class_name", "attack", "attack_type", "target"]);
const decimalNumber = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;

export type CsvSample = {
  headers: string[];
  row: string[];
  rowNumber: number;
};

export type MappedCsvSample = {
  values: Record<string, string>;
  valueKinds: Record<string, "number" | "string">;
  missingFeatures: string[];
  imputedFeatures: string[];
  invalidFeatures: string[];
  groundTruth: string;
};

class CsvRecordParser {
  private row: string[] = [];
  private field = "";
  private inQuotes = false;
  private quotePending = false;
  private closedQuote = false;
  private skipLineFeed = false;
  private recordStarted = false;

  push(text: string, final = false): string[][] {
    const records: string[][] = [];
    for (const character of text) {
      if (this.skipLineFeed) {
        this.skipLineFeed = false;
        if (character === "\n") continue;
      }

      if (this.inQuotes && this.quotePending) {
        if (character === "\"") {
          this.field += "\"";
          this.quotePending = false;
          continue;
        }
        this.inQuotes = false;
        this.quotePending = false;
        this.closedQuote = true;
      }

      if (this.inQuotes) {
        if (character === "\"") this.quotePending = true;
        else this.field += character;
        continue;
      }

      if (character === "\"" && this.field.length === 0) {
        this.inQuotes = true;
        this.recordStarted = true;
      } else if (character === ",") {
        this.row.push(this.field);
        this.field = "";
        this.recordStarted = true;
        this.closedQuote = false;
      } else if (character === "\r" || character === "\n") {
        this.row.push(this.field);
        this.field = "";
        records.push(this.row);
        this.row = [];
        this.recordStarted = false;
        this.skipLineFeed = character === "\r";
        this.closedQuote = false;
      } else if (character === "\"") {
        throw new Error("CSV contains a quote inside an unquoted field.");
      } else {
        if (this.closedQuote) throw new Error("CSV contains characters after a closing quote.");
        this.field += character;
        this.recordStarted = true;
      }
    }

    if (final) {
      if (this.quotePending) {
        this.quotePending = false;
        this.inQuotes = false;
      }
      if (this.inQuotes) throw new Error("CSV ends inside a quoted field.");
      if (this.recordStarted || this.row.length > 0) {
        this.row.push(this.field);
        records.push(this.row);
        this.row = [];
        this.field = "";
        this.recordStarted = false;
      }
    }
    return records;
  }
}

export async function readCsvSample(file: File, dataRowIndex: number): Promise<CsvSample> {
  if (!Number.isInteger(dataRowIndex) || dataRowIndex < 0) {
    throw new Error("Enter a row number of 1 or greater.");
  }

  const reader = file.stream().getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const parser = new CsvRecordParser();
  let headers: string[] | null = null;
  let nextDataRow = 0;

  try {
    while (true) {
      const { value, done } = await reader.read();
      const decoded = decoder.decode(value, { stream: !done });
      for (const record of parser.push(decoded, done)) {
        if (headers === null) {
          headers = record;
          headers[0] = headers[0].replace(/^\uFEFF/, "");
          if (headers.some((header) => header.length === 0)) {
            throw new Error("CSV header contains an empty column name.");
          }
          if (new Set(headers).size !== headers.length) {
            throw new Error("CSV header contains duplicate column names.");
          }
          continue;
        }

        if (nextDataRow === dataRowIndex) {
          if (record.length !== headers.length) {
            throw new Error(`Selected row has ${record.length} values; expected ${headers.length} columns.`);
          }
          await reader.cancel();
          return { headers, row: record, rowNumber: dataRowIndex + 1 };
        }
        nextDataRow += 1;
      }
      if (done) break;
    }
  } catch (error) {
    if (error instanceof TypeError && error.message.includes("encoded data")) {
      throw new Error("CSV must be valid UTF-8 text.");
    }
    throw error;
  } finally {
    reader.releaseLock();
  }

  if (headers === null) throw new Error("CSV file is empty.");
  throw new Error(`Row ${dataRowIndex + 1} does not exist in this CSV.`);
}

export function mapCsvSample(headers: string[], row: string[]): MappedCsvSample {
  if (headers.length !== row.length) {
    throw new Error(`Selected row has ${row.length} values; expected ${headers.length} columns.`);
  }
  const headerIndexes = new Map(headers.map((header, index) => [header, index]));
  const missingColumns = features.filter((feature) => !headerIndexes.has(feature.name)).map((feature) => feature.name);
  if (missingColumns.length) {
    throw new Error(`CSV is missing required model features: ${missingColumns.join(", ")}`);
  }

  const values: Record<string, string> = {};
  const valueKinds: Record<string, "number" | "string"> = {};
  const missingFeatures: string[] = [];
  const imputedFeatures: string[] = [];
  const invalidFeatures: string[] = [];

  for (const feature of features) {
    const sourceValue = row[headerIndexes.get(feature.name)!];
    const isMissing = sourceValue.trim() === "";
    if (isMissing) missingFeatures.push(feature.name);
    const value = isMissing && feature.missingFillValue !== undefined
      ? String(feature.missingFillValue)
      : sourceValue;
    if (isMissing && feature.missingFillValue !== undefined) imputedFeatures.push(feature.name);
    values[feature.name] = value;

    if (feature.inputKind === "mixed") {
      const isKnownString = feature.knownValues?.some((known) => typeof known === "string" && known === value) ?? false;
      valueKinds[feature.name] = isKnownString || !decimalNumber.test(value) ? "string" : "number";
    } else {
      valueKinds[feature.name] = feature.inputKind;
    }

    if (value.trim() !== "" && valueKinds[feature.name] === "number") {
      const numericValue = Number(value);
      if (!decimalNumber.test(value) || !Number.isFinite(numericValue) ||
        (feature.numericKind === "integer" && !Number.isInteger(numericValue))) {
        invalidFeatures.push(feature.name);
      }
    }
  }

  const labelIndexes = headers
    .map((header, index) => ({ header: header.trim().toLowerCase(), index }))
    .filter(({ header }) => recognizedLabelColumns.has(header));
  const labelIndex = labelIndexes.length === 1 ? labelIndexes[0].index : -1;
  const groundTruth = labelIndex >= 0 && row[labelIndex] !== "" ? row[labelIndex] : "Unknown";

  return { values, valueKinds, missingFeatures, imputedFeatures, invalidFeatures, groundTruth };
}
