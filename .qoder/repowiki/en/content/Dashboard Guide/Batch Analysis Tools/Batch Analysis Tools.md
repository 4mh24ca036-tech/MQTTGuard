# Batch Analysis Tools

<cite>
**Referenced Files in This Document**
- [App.tsx](file://dashboard/src/App.tsx)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [main.py](file://backend/main.py)
- [batch.py](file://backend/batch.py)
- [test_batch.py](file://backend/tests/test_batch.py)
- [batchTools.test.mjs](file://dashboard/tests/batchTools.test.mjs)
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
10. [Appendices](#appendices)

## Introduction
The batch analysis tools section of the dashboard enables large-scale CSV processing for MQTT traffic features. Users upload a feature CSV, and the system classifies every record using the saved Random Forest pipeline. The interface shows progress while processing, then presents statistical summaries, attack distribution charts, class distribution metrics, timing statistics, and a per-record results table. Rejected rows are explicitly reported with their original row number and the preprocessing or model rejection reason.

This documentation explains:
- How the file upload interface works.
- How batch processing is performed on the backend.
- What the batch summary data structure contains.
- How visualizations represent attack distributions, class distributions, and performance metrics.
- How to prepare datasets, interpret outputs, and optimize performance for large files.

## Project Structure
The batch analysis feature spans both frontend and backend code:

- Frontend dashboard components handle file selection, validation, live elapsed-time tracking, result rendering, and CSV export.
- Backend FastAPI endpoints receive raw CSV bodies, validate size and encoding, run chunked classification, and return a structured JSON summary.
- Shared metadata defines supported classes, feature names, and value types.
- Tests verify error handling, label column detection, truncation behavior, and consistency with single-row predictions.

```mermaid
graph TB
subgraph "Dashboard Frontend"
App["App.tsx<br/>BatchAnalysis component"]
BatchTools["batchTools.ts<br/>Validation, formatting, distributions"]
CsvTools["csvTools.ts<br/>Single-row CSV parsing utilities"]
ModelMeta["modelMetadata.ts<br/>Classes, features, value kinds"]
end
subgraph "Backend API"
MainPy["main.py<br/>FastAPI routes"]
BatchPy["batch.py<br/>Chunked CSV analysis"]
end
App --> BatchTools
App --> CsvTools
App --> ModelMeta
App --> MainPy
MainPy --> BatchPy
```

**Diagram sources**
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [main.py:87-123](file://backend/main.py#L87-L123)
- [batch.py:51-165](file://backend/batch.py#L51-L165)

**Section sources**
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [main.py:87-123](file://backend/main.py#L87-L123)
- [batch.py:51-165](file://backend/batch.py#L51-L165)

## Core Components
The batch analysis workflow is built around these core pieces:

| Component | Responsibility | Key Behaviors |
|---|---|---|
| `BatchAnalysis` (frontend) | Uploads CSV, tracks elapsed time, renders results | Validates file, calls `/predict/batch`, displays summary cards, charts, tables, and rejections |
| `batchTools.ts` | Client-side helpers | File validation, percentage formatting, class/attack distributions, result CSV builder |
| `main.py` | FastAPI endpoint | Enforces upload size, decodes UTF-8, delegates to `analyse_csv`, returns `BatchSummary` |
| `batch.py` | Batch processing engine | Reads CSV in chunks, predicts via frozen pipeline, reports classified/rejected rows, computes metrics |
| `modelMetadata.ts` | Schema and class definitions | Defines six classes, 33 required features, input kinds, and known categories |
| `csvTools.ts` | Single-row CSV utilities | Streams CSV reading and mapping; useful context for expected CSV shape |

**Section sources**
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [main.py:87-123](file://backend/main.py#L87-L123)
- [batch.py:51-165](file://backend/batch.py#L51-L165)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

## Architecture Overview
The batch analysis flow starts in the dashboard UI and ends with a structured JSON response containing aggregate statistics and per-record details.

```mermaid
sequenceDiagram
participant User as "User"
participant Dashboard as "BatchAnalysis UI"
participant BatchTools as "batchTools.ts"
participant Api as "FastAPI /predict/batch"
participant Engine as "analyse_csv"
participant Pipeline as "Saved model pipeline"
User->>Dashboard : Select CSV and click Analyse dataset
Dashboard->>BatchTools : validateCsvFile(file)
BatchTools-->>Dashboard : Validation result
Dashboard->>Api : POST /predict/batch with CSV body
Api->>Api : Check upload size and UTF-8 decoding
Api->>Engine : analyse_csv(text, artifacts, file_name)
Engine->>Pipeline : Predict chunked feature frames
Pipeline-->>Engine : Class IDs or rejection errors
Engine->>Engine : Build BatchSummary with counts and records
Engine-->>Api : BatchSummary
Api-->>Dashboard : JSON BatchSummary
Dashboard->>Dashboard : Render summary, charts, tables, rejections
```

**Diagram sources**
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:87-123](file://backend/main.py#L87-L123)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

## Detailed Component Analysis

### Batch Summary Data Structure
The batch summary is the central contract between backend and frontend. It captures total records processed, successful predictions, invalid records, and API-related outcomes through its fields.

| Field | Meaning | Notes |
|---|---|---|
| `file_name` | Name of the uploaded CSV used for reporting | Cleaned by the API before use |
| `total_records` | Total data rows read from the CSV | Always reflects full file count |
| `classified_records` | Rows successfully predicted | Includes legitimate and suspicious |
| `rejected_records` | Rows rejected by preprocessing or model encoder | Never silently dropped |
| `prediction_counts` | Count per class name | Includes zero-count classes |
| `legitimate_records` | Number of legitimate predictions | Derived from prediction counts |
| `suspicious_records` | Non-legitimate predictions | Equals `classified_records - legitimate_records` |
| `processing_seconds` | Time spent analysing the file | Rounded to milliseconds |
| `records_per_second` | Throughput metric | Zero when no time elapsed |
| `label_column` | Detected dataset label column | Only set when exactly one recognized label column exists |
| `chunk_size` | Chunk size used during CSV reading | Default is 2000 |
| `records` | Per-record results returned to the client | Truncated at a maximum for payload size |
| `records_truncated` | Whether more records exist than returned | True when `total_records > len(records)` |
| `rejected` | Explicit list of rejected rows with reasons | Truncated independently from `records` |
| `rejected_truncated` | Whether more rejected rows exist than listed | True when `rejected_records > len(rejected)` |

```mermaid
classDiagram
class BatchSummary {
+string file_name
+int total_records
+int classified_records
+int rejected_records
+dict~string,int~ prediction_counts
+int legitimate_records
+int suspicious_records
+float processing_seconds
+float records_per_second
+string label_column
+int chunk_size
+BatchRecord[] records
+bool records_truncated
+RejectedRecord[] rejected
+bool rejected_truncated
}
class BatchRecord {
+int row_number
+string dataset_label
+string status
+string prediction
+int class_id
+string rejection_reason
}
class RejectedRecord {
+int row_number
+string reason
}
BatchSummary --> BatchRecord : "contains"
BatchSummary --> RejectedRecord : "contains"
```

**Diagram sources**
- [batch.py:33-68](file://backend/batch.py#L33-L68)
- [batch.py:51-68](file://backend/batch.py#L51-L68)

**Section sources**
- [batch.py:33-68](file://backend/batch.py#L33-L68)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [test_batch.py:55-71](file://backend/tests/test_batch.py#L55-L71)
- [test_batch.py:151-164](file://backend/tests/test_batch.py#L151-L164)

### File Upload Interface and Validation
The dashboard’s batch upload interface provides:
- A file picker restricted to CSV files.
- Client-side validation for empty files, non-CSV extensions, and oversized uploads.
- A selected-file status showing file name, byte size, and readiness.
- An “Analyse dataset” button that sends the raw CSV body to the backend.

Client-side validation rules:
- Must select a file.
- Must have a `.csv` extension.
- Must not be empty.
- Must not exceed 50 MB.

The backend enforces the same 50 MB limit and rejects non-UTF-8 text.

```mermaid
flowchart TD
Start(["User selects CSV"]) --> ValidateClient["Validate file name, extension, size"]
ValidateClient --> Valid{"Valid?"}
Valid --> |No| ShowError["Show validation message"]
Valid --> |Yes| Submit["POST /predict/batch with CSV body"]
Submit --> ValidateServer["Check upload size and UTF-8"]
ValidateServer --> ServerValid{"Valid?"}
ServerValid --> |No| ApiError["Return HTTP error with detail"]
ServerValid --> |Yes| Process["Run analyse_csv"]
Process --> ReturnSummary["Return BatchSummary JSON"]
```

**Diagram sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:94-118](file://backend/main.py#L94-L118)

**Section sources**
- [App.tsx:861-898](file://dashboard/src/App.tsx#L861-L898)
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:94-118](file://backend/main.py#L94-L118)

### Batch Processing Logic
The backend processes the CSV in chunks rather than loading the entire file into memory at once. For each chunk:
- Required model feature columns are validated.
- Optional label columns are detected only when unambiguous.
- Each row is either classified or rejected.
- Prediction counts are updated.
- Row-level records are appended up to a maximum.
- Rejected rows are collected up to an independent maximum.

If a whole-chunk prediction fails, the engine falls back to predicting row by row so that exact rejection reasons can be attributed to specific rows.

```mermaid
flowchart TD
Entry(["analyse_csv"]) --> StripBom["Strip UTF-8 BOM if present"]
StripBom --> EmptyCheck{"Content empty?"}
EmptyCheck --> |Yes| RaiseEmpty["Raise InvalidCsvError"]
EmptyCheck --> |No| ReadHeader["Read CSV header"]
ReadHeader --> MissingFeatures{"All required features present?"}
MissingFeatures --> |No| RaiseMissing["Raise InvalidCsvError"]
MissingFeatures --> DetectLabel["Detect label column"]
DetectLabel --> IterateChunks["Iterate CSV in chunks"]
IterateChunks --> PredictChunk["Predict chunk"]
PredictChunk --> ChunkOk{"Chunk succeeded?"}
ChunkOk --> |Yes| MapOutcomes["Map class names and IDs"]
ChunkOk --> |No| FallbackRows["Fallback to row-by-row prediction"]
FallbackRows --> MapOutcomes
MapOutcomes --> UpdateCounts["Update totals and prediction_counts"]
UpdateCounts --> AppendRecords["Append records and rejected rows"]
AppendRecords --> MoreChunks{"More chunks?"}
MoreChunks --> |Yes| IterateChunks
MoreChunks --> |No| BuildSummary["Build BatchSummary"]
BuildSummary --> Exit(["Return summary"])
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)
- [test_batch.py:167-182](file://backend/tests/test_batch.py#L167-L182)

### Visualization Components
The dashboard renders several visualization components after receiving a batch summary:

| Visualization | Source Data | Interpretation |
|---|---|---|
| **Class distribution chart** | `classDistribution(summary)` | Shows all six classes, including legitimate, using `classified_records` as the denominator |
| **Attack distribution chart** | `attackDistribution(summary)` | Shows only the five attack classes, excluding legitimate, using `suspicious_records` as the denominator |
| **Results table** | `resultsTableRows(summary)` | Displays up to a fixed number of rows; supports download of the full result CSV |
| **Rejections table** | `summary.rejected` | Lists rows rejected by preprocessing or the model, with reasons |
| **Metric cards** | Summary fields | Total records, classified, rejected, legitimate, suspicious, processing time, and throughput |

The class order is derived from the saved class ID mapping so charts remain stable across runs.

```mermaid
graph LR
Summary["BatchSummary"] --> ClassDist["classDistribution()"]
Summary --> AttackDist["attackDistribution()"]
Summary --> ResultsRows["resultsTableRows()"]
Summary --> DownloadCsv["buildResultsCsv()"]
ClassDist --> ChartAll["All six classes"]
AttackDist --> ChartAttacks["Suspicious attacks only"]
ResultsRows --> Table["Results table"]
DownloadCsv --> Export["Download predictions CSV"]
```

**Diagram sources**
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)
- [batchTools.ts:105-120](file://dashboard/src/batchTools.ts#L105-L120)
- [App.tsx:928-997](file://dashboard/src/App.tsx#L928-L997)

**Section sources**
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)
- [batchTools.ts:105-120](file://dashboard/src/batchTools.ts#L105-L120)
- [App.tsx:928-997](file://dashboard/src/App.tsx#L928-L997)
- [batchTools.test.mjs:59-76](file://dashboard/tests/batchTools.test.mjs#L59-L76)

### Progress Tracking During Batch Processing
While the backend performs classification, the frontend tracks elapsed time locally. This gives users immediate feedback even though the server does not stream intermediate progress.

Key behaviors:
- The “Analysing…” state disables further uploads.
- A timer updates every 250 milliseconds.
- Elapsed seconds are formatted as milliseconds, seconds, or minutes and seconds.
- After completion, the final `processing_seconds` from the backend replaces the local estimate.

```mermaid
stateDiagram-v2
[*] --> Idle
Idle --> Analysing : "Analyse dataset"
Analysing --> Analysing : "Timer updates elapsed time"
Analysing --> Complete : "Response received"
Analysing --> Error : "HTTP or JSON error"
Complete --> Idle : "Clear or upload new file"
Error --> Idle : "Clear error and retry"
```

**Diagram sources**
- [App.tsx:788-794](file://dashboard/src/App.tsx#L788-L794)
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)
- [batchTools.ts:62-68](file://dashboard/src/batchTools.ts#L62-L68)

**Section sources**
- [App.tsx:788-794](file://dashboard/src/App.tsx#L788-L794)
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)
- [batchTools.ts:62-68](file://dashboard/src/batchTools.ts#L62-L68)

### Result Tables and Pagination
The results table shows a capped subset of returned records for readability. However, the underlying summary still counts all records, and the downloadable CSV includes all returned rows.

Important limits:
- Maximum visible table rows: 200.
- Maximum returned result rows from the backend: 20,000.
- Maximum tracked rejected rows: 500.
- Chunk size: 2,000.

The footer indicates how many rows are shown versus how many were returned, and whether additional records were counted but not returned.

```mermaid
flowchart TD
Summary["BatchSummary.records"] --> CapFrontend["Cap at 200 rows for table"]
Summary --> FullExport["Full exported CSV uses returned records"]
BackendLimit["MAX_RESULT_ROWS = 20,000"] --> Summary
RejectionLimit["MAX_REJECTED_ROWS = 500"] --> Rejections["Rejected rows list"]
CapFrontend --> Table["UI table"]
FullExport --> Download["Download predictions CSV"]
```

**Diagram sources**
- [batchTools.ts:39-42](file://dashboard/src/batchTools.ts#L39-L42)
- [batchTools.ts:92-99](file://dashboard/src/batchTools.ts#L92-L99)
- [batch.py:21-24](file://backend/batch.py#L21-L24)
- [batch.py:139-140](file://backend/batch.py#L139-L140)
- [batch.py:119-120](file://backend/batch.py#L119-L120)

**Section sources**
- [batchTools.ts:39-42](file://dashboard/src/batchTools.ts#L39-L42)
- [batchTools.ts:92-99](file://dashboard/src/batchTools.ts#L92-L99)
- [batch.py:21-24](file://backend/batch.py#L21-L24)
- [batch.py:139-140](file://backend/batch.py#L139-L140)
- [batch.py:119-120](file://backend/batch.py#L119-L120)

### Dataset Label Handling
The backend recognizes a small set of label column names:
- `label`
- `class`
- `class_name`
- `attack`
- `attack_type`
- `target`

A label column is used only when exactly one recognized column is present. If none or multiple are found, labels are not inferred, and dataset labels appear as unknown in the results table.

**Section sources**
- [batch.py:25-26](file://backend/batch.py#L25-L26)
- [batch.py:95-97](file://backend/batch.py#L95-L97)
- [test_batch.py:127-148](file://backend/tests/test_batch.py#L127-L148)

## Dependency Analysis
The batch analysis feature has clear layering:

- The dashboard imports batch helper functions and type definitions.
- The dashboard depends on model metadata for class names, feature names, and value kinds.
- The backend FastAPI route depends on the batch analysis engine.
- The batch engine depends on the saved model artifacts and pipeline.

```mermaid
graph TB
AppTs["App.tsx"] --> BatchToolsTs["batchTools.ts"]
AppTs --> CsvToolsTs["csvTools.ts"]
AppTs --> ModelMetaTs["modelMetadata.ts"]
MainPy["main.py"] --> BatchPy["batch.py"]
BatchPy --> ModelArtifacts["ModelArtifacts / pipeline"]
```

**Diagram sources**
- [App.tsx:6-18](file://dashboard/src/App.tsx#L6-L18)
- [main.py:13-18](file://backend/main.py#L13-L18)
- [batch.py:18-19](file://backend/batch.py#L18-L19)

**Section sources**
- [App.tsx:6-18](file://dashboard/src/App.tsx#L6-L18)
- [main.py:13-18](file://backend/main.py#L13-L18)
- [batch.py:18-19](file://backend/batch.py#L18-L19)

## Performance Considerations
To optimize batch processing for large files:

| Area | Recommendation | Reason |
|---|---|---|
| File size | Keep CSV under 50 MB | Both frontend and backend enforce this limit |
| Feature quality | Include all 33 required features | Missing features cause a 422 error |
| Label column | Use exactly one recognized label column | Ambiguous or missing labels prevent dataset label extraction |
| Category values | Use values learned by the saved encoder | Unseen categories are rejected and reported |
| Numeric values | Provide finite numbers matching integer or float expectations | Invalid numeric values may be preserved or rejected depending on preprocessing |
| Large datasets | Expect truncated result rows in the UI | The table caps at 200 rows; use the downloaded CSV for full results |
| Throughput monitoring | Use `processing_seconds` and `records_per_second` | These metrics show real processing speed |
| Memory usage | Avoid extremely large files | The backend reads in chunks, but very large payloads still increase request size and latency |

The backend uses a chunk size of 2,000 rows, which balances memory usage and prediction efficiency. When a chunk fails, it retries row by row to preserve accurate rejection attribution.

**Section sources**
- [batchTools.ts:39-42](file://dashboard/src/batchTools.ts#L39-L42)
- [batch.py:21-24](file://backend/batch.py#L21-L24)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)

## Troubleshooting Guide

### Common Upload Errors
| Symptom | Likely Cause | Resolution |
|---|---|---|
| “Choose a CSV file first.” | No file selected | Select a CSV file before analysing |
| “Select a .csv file.” | Wrong file extension | Rename or export as CSV |
| “The selected file is empty.” | Zero-byte file | Upload a file with data rows |
| “The selected file is larger than the 50 MB batch limit.” | File exceeds size limit | Split the dataset or reduce features |
| “The uploaded file must be UTF-8 text.” | Non-UTF-8 encoding | Save or convert the CSV to UTF-8 |
| “Missing required model features.” | CSV lacks required columns | Add all 33 model feature columns |
| “Unseen category in feature...” | Value not in saved vocabulary | Use exact categories expected by the model |

### Interpreting Statistical Outputs
- **Total records**: All rows read from the CSV.
- **Classified**: Rows successfully predicted by the model.
- **Rejected**: Rows refused by preprocessing or the model encoder.
- **Legitimate**: Predictions labeled as normal MQTT traffic.
- **Suspicious**: Non-legitimate predictions; used as the denominator for attack distribution percentages.
- **Processing time**: Wall-clock time taken by the backend analysis.
- **Records per second**: Throughput metric calculated from total records and elapsed time.

### Diagnosing Rejections
Rejected rows are important because they are never silently dropped. Use the rejections table to identify:
- Missing or blank required features.
- Invalid numeric values.
- Categories not seen during model training.
- Preprocessing failures.

The backend stores both per-record rejection reasons and a separate truncated list of rejected rows.

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:94-121](file://backend/main.py#L94-L121)
- [batch.py:117-140](file://backend/batch.py#L117-L140)
- [batch.py:192-196](file://backend/batch.py#L192-L196)
- [test_batch.py:74-90](file://backend/tests/test_batch.py#L74-L90)

## Conclusion
The batch analysis tools provide a complete workflow for large-scale MQTT feature CSV classification. The dashboard offers a clear upload interface, live elapsed-time feedback, and rich visual summaries. The backend ensures robust chunked processing, explicit rejection reporting, and consistent metrics. Users should prepare datasets with all required features, use recognized label columns when available, and rely on the downloadable results CSV for full row-level inspection.

## Appendices

### Batch Summary Fields Reference
| Field | Type | Description |
|---|---|---|
| `file_name` | string | Uploaded file name used in reports |
| `total_records` | integer | Total rows read from CSV |
| `classified_records` | integer | Rows predicted successfully |
| `rejected_records` | integer | Rows rejected by preprocessing or model |
| `prediction_counts` | object | Counts per class name |
| `legitimate_records` | integer | Legitimate-class predictions |
| `suspicious_records` | integer | Non-legitimate predictions |
| `processing_seconds` | number | Processing duration |
| `records_per_second` | number | Throughput |
| `label_column` | string or null | Detected label column |
| `chunk_size` | integer | Chunk size used |
| `records` | array | Returned per-record results |
| `records_truncated` | boolean | Whether more records exist than returned |
| `rejected` | array | Explicit rejected rows with reasons |
| `rejected_truncated` | boolean | Whether more rejected rows exist than listed |

**Section sources**
- [batch.py:51-68](file://backend/batch.py#L51-L68)
- [batch.py:147-165](file://backend/batch.py#L147-L165)