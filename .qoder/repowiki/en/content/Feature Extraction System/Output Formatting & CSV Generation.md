# Output Formatting & CSV Generation

<cite>
**Referenced Files in This Document**
- [feature_extractor.py](file://src/feature_extractor.py)
- [extract_pcap.py](file://src/extract_pcap.py)
- [feature_validator.py](file://src/feature_validator.py)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [mqttguard_test_features.csv](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv)
- [mqttguard_test_features.json](file://results/pcap_validation_20261108_1852/mqttguard_test_features.json)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)

## Introduction
This document explains how MQTTGuard transforms raw PCAP captures into a standardized, model-compatible CSV feature format and how that output integrates with downstream ML pipelines. It focuses on:

- The CSV schema and strict column ordering required by the trained Random Forest preprocessing pipeline.
- How extracted features are serialized to CSV and validated for compatibility.
- The `ExtractionResult` dataclass structure and its role in reporting timing, record counts, and error tracking.
- File I/O behavior, encoding considerations, and performance characteristics for large-scale processing.
- How the dashboard consumes the same feature contract through TypeScript utilities.

The system is designed so that any CSV produced by the extraction pipeline can be consumed directly by the frozen preprocessing and model components without manual reformatting.

## Project Structure
The output formatting and CSV generation responsibilities are split between Python extraction/validation code and frontend CSV consumption utilities:

- Python side:
  - Feature extraction from PCAP using TShark.
  - DataFrame construction and CSV serialization.
  - Validation against the expected 33-feature contract.
  - Extraction report generation alongside the CSV.
- Dashboard side:
  - Streaming CSV parsing.
  - Mapping CSV rows to the model feature contract.
  - Missing-value imputation and value-kind inference.

```mermaid
graph TB
subgraph "Python Extraction"
FE["FeatureExtractor<br/>PCAP -> DataFrame -> CSV"]
FV["FeatureValidator<br/>DataFrame -> Compatibility Report"]
CLI["extract_pcap.py<br/>CLI orchestration"]
end
subgraph "Model Contract"
FC["features.json<br/>Ordered 33 features"]
PREP["Frozen Preprocessing<br/>Random Forest Pipeline"]
end
subgraph "Dashboard"
DCSV["csvTools.ts<br/>Streaming CSV parser"]
DMETA["modelMetadata.ts<br/>Feature contract metadata"]
end
FE --> |Writes| CSV["Output CSV<br/>33 columns"]
FE --> |Produces| ER["ExtractionResult<br/>Timing, counts, errors"]
CLI --> FE
CLI --> FV
FV --> |Validates| CSV
CSV --> PREP
CSV --> DCSV
DCSV --> DMETA
FE --> FC
FV --> FC
```

**Diagram sources**
- [feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:21-34](file://src/feature_validator.py#L21-L34)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [extract_pcap.py:131-214](file://src/extract_pcap.py#L131-L214)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

**Section sources**
- [feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [extract_pcap.py:1-240](file://src/extract_pcap.py#L1-L240)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Core Components
This section summarizes the key classes and artifacts involved in output formatting and CSV generation.

- `ExtractionResult`: Dataclass returned by the extractor describing input/output paths, record count, TShark version, elapsed time, and collected errors/warnings.
- `FeatureExtractor`: Orchestrates TShark execution, parses tabular output into a pandas DataFrame, validates column count/ordering, and writes the final CSV.
- `FeatureValidator`: Validates the resulting DataFrame against the expected 33-feature contract and optional category vocabularies; produces a `ValidationReport`.
- `extract_pcap.py`: CLI entry point that runs extraction, optionally validation, and writes an extraction JSON report next to the CSV.
- Dashboard utilities:
  - `CsvRecordParser` and `readCsvSample` parse CSV streams safely.
  - `mapCsvSample` maps headers and row values to the model feature contract, including missing-value imputation and numeric/string classification.
  - `modelMetadata.ts` defines the expected feature names, input kinds, and example categories.

**Section sources**
- [feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:21-34](file://src/feature_validator.py#L21-L34)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [extract_pcap.py:131-214](file://src/extract_pcap.py#L131-L214)
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)

## Architecture Overview
The end-to-end flow converts PCAP files into a fixed-schema CSV compatible with the frozen preprocessing pipeline.

```mermaid
sequenceDiagram
participant User as "User or Automation"
participant CLI as "extract_pcap.py"
participant FE as "FeatureExtractor"
participant TS as "TShark"
participant FS as "File System"
participant FV as "FeatureValidator"
participant Model as "Frozen Preprocessing / Model"
User->>CLI : Run extraction with input PCAP and output CSV path
CLI->>FE : Initialize extractor (tshark path, features, decode-as)
CLI->>FE : verify_tshark_installed()
FE->>TS : Execute field extraction command
TS-->>FE : Tabular field output
FE->>FE : Parse output to DataFrame
FE->>FS : Write CSV with 33 ordered columns
FE-->>CLI : Return ExtractionResult
CLI->>FV : Validate DataFrame if model directory provided
FV-->>CLI : ValidationReport
CLI->>FS : Save extraction JSON report beside CSV
CLI-->>User : Exit code based on errors/validation
Model->>FS : Read CSV for training/inference
```

**Diagram sources**
- [extract_pcap.py:131-214](file://src/extract_pcap.py#L131-L214)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

## Detailed Component Analysis

### ExtractionResult Dataclass
`ExtractionResult` provides structured metadata about each extraction run:

- `input_file`: Original PCAP path.
- `output_csv`: Path where the CSV was written.
- `record_count`: Number of feature records written to CSV.
- `tshark_version`: Version string used during extraction.
- `extraction_time_seconds`: Wall-clock duration of the extraction process.
- `errors`: List of error messages encountered during extraction.
- `warnings`: List of non-fatal warnings (for example, no MQTT packets found).

This object is the single source of truth for extraction diagnostics and is embedded into the JSON report saved next to the CSV.

```mermaid
classDiagram
class ExtractionResult {
+string input_file
+string output_csv
+int record_count
+string tshark_version
+float extraction_time_seconds
+string[] errors
+string[] warnings
}
```

**Diagram sources**
- [feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)

**Section sources**
- [feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)
- [extract_pcap.py:193-214](file://src/extract_pcap.py#L193-L214)

### FeatureExtractor and CSV Serialization
`FeatureExtractor` performs the core transformation:

- Loads the 33-feature list either from a JSON file or uses built-in defaults.
- Verifies TShark availability and caches its version.
- Builds a TShark command that outputs CSV with:
  - Header row enabled.
  - Comma separator.
  - Double-quote quoting.
- Executes TShark and parses its stdout into a pandas DataFrame.
- Validates column count and order against the expected 33 features.
- Writes the DataFrame to CSV without index.
- Returns `ExtractionResult` with timing and diagnostic information.

Key behaviors:
- Column renaming ensures the DataFrame columns match the requested feature names even if TShark returns different labels.
- Empty output results in a DataFrame with the correct header but zero rows.
- Errors and warnings are accumulated and surfaced in `ExtractionResult`.

```mermaid
flowchart TD
Start(["Start extract_from_pcap"]) --> ValidateInput["Validate PCAP path and suffix"]
ValidateInput --> EnsureDir["Ensure output directory exists"]
EnsureDir --> VerifyTShark["Verify TShark installed"]
VerifyTShark --> BuildCmd["Build TShark command<br/>with 33 -e fields"]
BuildCmd --> RunTShark["Run TShark and capture stdout"]
RunTShark --> ParseDF["Parse stdout to DataFrame"]
ParseDF --> ValidateCols["Validate column count and order"]
ValidateCols --> WriteCSV["Write DataFrame to CSV<br/>no index"]
WriteCSV --> ComputeTime["Compute elapsed seconds"]
ComputeTime --> ReturnResult["Return ExtractionResult"]
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)

**Section sources**
- [feature_extractor.py:98-113](file://src/feature_extractor.py#L98-L113)
- [feature_extractor.py:115-164](file://src/feature_extractor.py#L115-L164)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### CSV Schema and Column Ordering Requirements
The CSV must contain exactly 33 columns in the exact order defined by the model contract. The canonical order is stored in:

- `FeatureExtractor.DEFAULT_FEATURES`
- `FeatureValidator.EXPECTED_FEATURES`
- `models/rf_baseline_seed7/.../features.json`
- `dashboard/src/modelMetadata.ts` feature definitions

The first row is the header containing these 33 feature names. Each subsequent row represents one packet-level feature vector. Values may be strings, hex-encoded payloads, booleans, integers, or floating-point numbers depending on the feature.

Example schema header (from generated output):
- `tcp.flags,tcp.time_delta,tcp.len,mqtt.conack.flags,...,mqtt.willtopic_len`

Column ordering is critical because the frozen preprocessing pipeline expects features at fixed positions. Any deviation causes validation failures or model encoding errors.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [mqttguard_test_features.csv:1-1](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv#L1-L1)

### Validation and Compatibility Reporting
`FeatureValidator` checks:

- Presence of all 33 expected columns.
- Exact column count.
- Unexpected extra columns.
- Column ordering.
- Completely empty rows.
- Numeric range sanity checks for selected fields.
- Unseen categorical values when category vocabularies are available.

It returns a `ValidationReport` with:
- `total_records`, `valid_records`, `incompatible_records`.
- Missing value statistics per column.
- Unseen category statistics per column.
- Column and value error lists.
- A boolean `is_compatible` flag.

The CLI uses this report to determine exit codes and to include validation details in the extraction JSON report.

```mermaid
flowchart TD
VStart(["validate(df)"]) --> CheckEmpty{"DataFrame empty?"}
CheckEmpty --> |Yes| ReportEmpty["Append warning<br/>Validate columns anyway"]
CheckEmpty --> |No| ValidateCols["_validate_columns()"]
ReportEmpty --> LoadCategories["Load categories if configured"]
ValidateCols --> HasColErrors{"Column errors?"}
HasColErrors --> |Yes| SetIncompatible["Mark incompatible"]
HasColErrors --> |No| ValidateValues["_validate_values()"]
ValidateValues --> LoadCategories
LoadCategories --> CategoriesAvailable{"Categories loaded?"}
CategoriesAvailable --> |Yes| ValidateCats["_validate_categories()"]
CategoriesAvailable --> |No| ReportCatFailure["Report unavailable categories"]
ValidateCats --> ComputeCompat["Compute valid/incompatible counts"]
ReportCatFailure --> ComputeCompat
ComputeCompat --> ReturnReport(["Return ValidationReport"])
```

**Diagram sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-258](file://src/feature_validator.py#L228-L258)
- [feature_validator.py:260-307](file://src/feature_validator.py#L260-L307)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

**Section sources**
- [feature_validator.py:21-34](file://src/feature_validator.py#L21-L34)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_validator.py:350-436](file://src/feature_validator.py#L350-L436)

### CLI Orchestration and Extraction Reports
`extract_pcap.py` coordinates:

- Argument parsing for input PCAP, output CSV, TShark path, display filter, decode-as mapping, model directory, and report paths.
- Extractor initialization and TShark verification.
- Running extraction and logging timing and record counts.
- Optional validation against the model preprocessing artifacts.
- Writing a JSON extraction report next to the CSV with:
  - Input/output paths.
  - UTC timestamp.
  - TShark version.
  - Record count and elapsed time.
  - Errors and warnings.
  - Validation summary if performed.

Exit codes reflect whether extraction had errors or validation failed.

```mermaid
sequenceDiagram
participant CLI as "extract_pcap.py"
participant FE as "FeatureExtractor"
participant FV as "FeatureValidator"
participant FS as "File System"
CLI->>FE : initialize(tshark_path, features_json, decode_as)
CLI->>FE : verify_tshark_installed()
CLI->>FE : extract_from_pcap(pcap_path, output_csv, display_filter)
FE-->>CLI : ExtractionResult
alt model_dir provided
CLI->>FV : validate(DataFrame, input_file)
FV-->>CLI : ValidationReport
end
CLI->>FS : write extraction JSON beside CSV
CLI-->>CLI : set exit code based on errors/validation
```

**Diagram sources**
- [extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [extract_pcap.py:131-214](file://src/extract_pcap.py#L131-L214)

**Section sources**
- [extract_pcap.py:30-116](file://src/extract_pcap.py#L30-L116)
- [extract_pcap.py:131-214](file://src/extract_pcap.py#L131-L214)

### Dashboard CSV Consumption and Mapping
The dashboard reads CSVs using a streaming parser and maps them to the model feature contract:

- `CsvRecordParser` handles quoted fields, escaped quotes, and line endings robustly.
- `readCsvSample` reads a specific row from a streamed CSV, validates header uniqueness, and enforces UTF-8 decoding.
- `mapCsvSample` aligns CSV headers to the expected feature names, detects missing values, applies missing-value fills where defined, infers value kinds, and identifies invalid numeric entries.
- Label columns such as `label`, `class`, `attack`, etc., are recognized for ground-truth extraction.

This allows the dashboard to preview and validate user-uploaded CSVs before sending them to the backend for batch classification.

```mermaid
flowchart TD
Upload["User uploads CSV"] --> Stream["Stream bytes via FileReader"]
Stream --> Decode["UTF-8 decode stream"]
Decode --> Parse["CsvRecordParser.parse()"]
Parse --> Headers["Extract and validate headers"]
Headers --> RowPick["Select target row"]
RowPick --> Map["mapCsvSample(headers, row)"]
Map --> Impute["Apply missingFillValue where defined"]
Impute --> Classify["Infer number vs string vs mixed"]
Classify --> Result["MappedCsvSample for UI/backend"]
```

**Diagram sources**
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)

**Section sources**
- [csvTools.ts:21-96](file://dashboard/src/csvTools.ts#L21-L96)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [modelMetadata.ts:13-63](file://dashboard/src/modelMetadata.ts#L13-L63)

### Example Generated CSV and Metadata
A generated CSV from the validation workflow demonstrates the expected schema and content style:

- Header row contains the 33 feature names in the canonical order.
- Rows contain mixed types: hexadecimal flags, floating-point deltas, integer lengths, boolean-like flags, and hex-encoded payloads.
- An accompanying JSON report includes extraction metadata and validation status.

These examples confirm that the pipeline writes standard CSV text and pairs it with machine-readable metadata.

**Section sources**
- [mqttguard_test_features.csv:1-23](file://results/pcap_validation_20261108_1852/mqttguard_test_features.csv#L1-L23)
- [mqttguard_test_features.json:1-15](file://results/pcap_validation_20261108_1852/mqttguard_test_features.json#L1-L15)

## Dependency Analysis
The output formatting layer depends on several contracts and external tools:

- TShark: Provides raw field extraction; the extractor builds commands with explicit `-e` arguments for each of the 33 features.
- Pandas: Parses TShark output and serializes the DataFrame to CSV.
- Features contract:
  - `features.json` defines the canonical ordered list.
  - `FeatureExtractor.DEFAULT_FEATURES` and `FeatureValidator.EXPECTED_FEATURES` mirror this contract.
  - `modelMetadata.ts` mirrors the contract for the dashboard.
- Frozen preprocessing: Consumes the CSV assuming fixed column order and known categories.

```mermaid
graph LR
TShark["TShark"] --> FE["FeatureExtractor"]
Pandas["pandas"] --> FE
FE --> CSV["Standardized CSV"]
CSV --> PREP["Frozen Preprocessing"]
CSV --> Dashboard["Dashboard csvTools"]
FE --> FC["features.json"]
FV["FeatureValidator"] --> FC
Dashboard --> Meta["modelMetadata.ts"]
```

**Diagram sources**
- [feature_extractor.py:98-113](file://src/feature_extractor.py#L98-L113)
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

**Section sources**
- [feature_extractor.py:98-113](file://src/feature_extractor.py#L98-L113)
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Performance Considerations
- TShark execution has no timeout in the extractor, which is appropriate for large PCAP files but means long-running extractions should be monitored externally.
- Parsing TShark output uses pandas’ CSV reader over an in-memory string buffer; very large outputs increase memory usage.
- Column validation occurs after parsing; early validation could reduce work but would require additional buffering.
- CSV writing uses pandas’ default serializer; for extremely large datasets, consider chunked processing or streaming writers if needed.
- Dashboard CSV parsing is streaming-based, avoiding loading entire files into memory for preview operations.

Recommendations:
- Monitor system resources during extraction of multi-gigabyte PCAPs.
- Use display filters to limit TShark output to relevant traffic when possible.
- Keep the feature list aligned across Python and TypeScript to avoid costly remapping downstream.
- If batch processing many PCAPs, parallelize at the job level while ensuring TShark concurrency limits are respected.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

- TShark not found or version check fails:
  - Ensure TShark is installed and accessible at the configured path.
  - Check environment PATH or provide an explicit `--tshark` argument.
- No MQTT packets found:
  - Adjust the display filter or use `--decode-as` to map non-standard ports to MQTT.
- Wrong column count or missing columns:
  - Verify that the feature list matches `features.json` and that TShark successfully extracts all 33 fields.
- Column order mismatch:
  - The extractor renames columns to the expected order, but custom feature JSON must still define exactly 33 features in the correct order.
- Validation reports incompatibility:
  - Inspect `ValidationReport.column_errors`, `value_errors`, and `unseen_category_stats`.
  - Ensure the CSV contains all required features and that categorical values are within the frozen preprocessing vocabulary.
- Dashboard CSV parsing errors:
  - Ensure the file is valid UTF-8.
  - Ensure headers have no duplicates and no empty column names.
  - Ensure the selected row index exists and has the same number of fields as the header.

Operational tips:
- Always inspect the extraction JSON report next to the CSV for timing, version, and diagnostic details.
- When validating against a model directory, ensure `preprocessing.joblib` and related artifacts are present and loadable.
- For label-aware workflows, include a recognized label column such as `label`, `class`, `attack`, or `target`.

**Section sources**
- [feature_extractor.py:122-164](file://src/feature_extractor.py#L122-L164)
- [feature_extractor.py:206-259](file://src/feature_extractor.py#L206-L259)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

## Conclusion
MQTTGuard’s output formatting and CSV generation pipeline ensures that PCAP-derived features are transformed into a stable, 33-column CSV compatible with the frozen preprocessing and Random Forest model. The `ExtractionResult` dataclass centralizes extraction metadata, while `FeatureValidator` provides detailed compatibility diagnostics. The dashboard’s CSV utilities enforce the same feature contract on the frontend, enabling safe preview and validation before model consumption. By adhering to the canonical feature order and encoding rules, users can reliably integrate extracted features into broader MQTTGuard ML workflows.

[No sources needed since this section summarizes without analyzing specific files]