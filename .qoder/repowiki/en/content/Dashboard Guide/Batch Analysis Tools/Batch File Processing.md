# Batch File Processing

<cite>
**Referenced Files in This Document**
- [main.py](file://backend/main.py)
- [batch.py](file://backend/batch.py)
- [model.py](file://backend/model.py)
- [App.tsx](file://dashboard/src/App.tsx)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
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
This document explains the batch file processing functionality used to classify large CSV datasets with a saved MQTT anomaly model. It covers how CSV files are uploaded and validated, how large files are read efficiently, how records are parsed and validated, how predictions are computed, and how results and progress are presented in the dashboard. It also documents error handling for malformed data, network failures, and backend constraints, along with performance and memory considerations for both frontend and backend.

## Project Structure
The batch feature spans two layers:

- Backend (Python/FastAPI): exposes a raw-body CSV upload endpoint, validates schema, reads chunks, runs predictions through a frozen pipeline, and returns a structured summary with per-row outcomes.
- Frontend (React/TypeScript): validates selected files, streams sample rows from large CSVs for inspection, uploads the full file body, displays elapsed time and completion metrics, and renders prediction distributions and result tables.

```mermaid
graph TB
subgraph "Frontend"
UI["Dashboard UI<br/>BatchAnalysis component"]
Tools["batchTools.ts<br/>validation, formatting, distribution"]
CsvReader["csvTools.ts<br/>streaming CSV row reader"]
end
subgraph "Backend"
API["FastAPI /predict/batch<br/>main.py"]
Batch["analyse_csv + chunked prediction<br/>batch.py"]
Model["ModelArtifacts + pipeline<br/>model.py"]
end
UI --> Tools
UI --> CsvReader
UI --> API
API --> Batch
Batch --> Model
```

**Diagram sources**
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:21-70](file://backend/model.py#L21-L70)

**Section sources**
- [main.py:1-133](file://backend/main.py#L1-L133)
- [batch.py:1-206](file://backend/batch.py#L1-L206)
- [model.py:1-118](file://backend/model.py#L1-L118)
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

## Core Components
- Batch endpoint: FastAPI route that accepts raw CSV text, enforces size limits, decodes UTF-8, and delegates to the batch analyzer.
- Batch analyzer: Reads CSV in chunks, validates required features, optionally detects a dataset label column, predicts each record, and aggregates counts and per-row outcomes.
- Model artifacts loader: Loads the frozen pipeline, feature names, and class mapping without training or modifying the model.
- Dashboard batch UI: Validates file selection, shows an elapsed timer during analysis, renders summary metrics, class distributions, result tables, and downloadable results.
- Streaming CSV reader: Streams a single CSV row from a large file using the browser stream API for inspection before batch classification.

**Section sources**
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:21-70](file://backend/model.py#L21-L70)
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

## Architecture Overview
The batch workflow is a client-server flow where the frontend sends the entire CSV as the request body and the backend processes it in fixed-size chunks.

```mermaid
sequenceDiagram
participant User as "User"
participant UI as "Dashboard UI"
participant Tools as "batchTools.ts"
participant API as "FastAPI /predict/batch"
participant Analyzer as "analyse_csv"
participant Pipeline as "Saved model pipeline"
User->>UI : Select CSV file
UI->>Tools : validateCsvFile(file)
Tools-->>UI : validation result
UI->>UI : Start elapsed timer
UI->>API : POST /predict/batch with raw CSV body
API->>API : Check size limit and decode UTF-8
API->>Analyzer : analyse_csv(text, artifacts)
Analyzer->>Analyzer : Read header and validate required features
loop Chunked reading
Analyzer->>Pipeline : predict(chunk)
alt Chunk fails
Analyzer->>Pipeline : predict(row-by-row)
end
Analyzer->>Analyzer : Aggregate counts and per-row status
end
Analyzer-->>API : BatchSummary
API-->>UI : JSON BatchSummary
UI->>UI : Stop timer, render metrics and charts
```

**Diagram sources**
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

## Detailed Component Analysis

### CSV Upload Mechanism
- The frontend validates the selected file using `validateCsvFile`, checking extension, emptiness, and maximum upload size.
- The backend receives the raw request body at `/predict/batch` and enforces the same maximum upload size.
- The backend decodes the body as UTF-8 with BOM support and passes the text to the analyzer.

Key behaviors:
- Frontend rejects non-CSV files, empty files, and oversized files before upload.
- Backend rejects oversized uploads with a specific HTTP status and invalid encoding with a validation error.

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:87-121](file://backend/main.py#L87-L121)

### File Validation Processes
- Header validation: The backend reads only the header row to check required model features. Missing required features cause an immediate validation error.
- Label column detection: If exactly one recognized label column exists among allowed names, it is used to carry dataset labels alongside predictions; otherwise, no label is inferred.
- Row-level validation: Each row is processed by the frozen preprocessing/pipeline. Rows that fail are recorded as rejected with the encoder’s reason rather than being silently dropped.

Validation outcomes:
- Invalid CSV structure or missing features: HTTP 422 with a descriptive message.
- Unsupported feature values: Rejected rows include the exact rejection reason from the model preprocessing.

**Section sources**
- [batch.py:85-98](file://backend/batch.py#L85-L98)
- [batch.py:117-140](file://backend/batch.py#L117-L140)
- [batch.py:192-196](file://backend/batch.py#L192-L196)

### Streaming Approach for Large Files
- Frontend streaming reader: `readCsvSample` uses the browser `ReadableStream` API to parse CSV incrementally, decoding UTF-8 and stopping once the requested row is found. This avoids loading the entire file into memory when inspecting a single row.
- Backend chunked reading: `pd.read_csv(..., chunksize=...)` iterates over fixed-size chunks, reducing peak memory usage while scanning the whole dataset.

Streaming characteristics:
- Frontend: incremental parsing, early termination after target row, explicit UTF-8 validation.
- Backend: chunk iteration with low-memory pandas options, then selective fallback to row-by-row prediction if a chunk fails.

**Section sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [batch.py:108-143](file://backend/batch.py#L108-L143)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

### Batch Processing Workflow
The batch workflow performs these steps:

1. Remove optional BOM and reject empty content.
2. Parse header and verify all required model features exist.
3. Detect an unambiguous dataset label column if present.
4. Iterate over chunks:
   - Select required columns in order.
   - Predict the chunk via the pipeline.
   - On failure, retry row-by-row to attribute rejections precisely.
5. Build per-row records with classification outcome or rejection reason.
6. Aggregate totals, prediction counts, legitimate/suspicious counts, timing, and truncation flags.

```mermaid
flowchart TD
Start(["Start analyse_csv"]) --> StripBom["Strip BOM and check non-empty"]
StripBom --> ParseHeader["Parse header and validate required features"]
ParseHeader --> DetectLabel["Detect label column if unique"]
DetectLabel --> InitState["Initialize counters and timing"]
InitState --> ReadChunks["Read CSV in chunks"]
ReadChunks --> PredictChunk{"Predict chunk successfully?"}
PredictChunk --> |Yes| MapOutcomes["Map predictions to class name and ID"]
PredictChunk --> |No| Fallback["Fallback to row-by-row prediction"]
Fallback --> MapOutcomes
MapOutcomes --> BuildRecord["Build classified or rejected record"]
BuildRecord --> UpdateCounts["Update totals and prediction counts"]
UpdateCounts --> NextChunk{"More chunks?"}
NextChunk --> |Yes| ReadChunks
NextChunk --> |No| ComputeMetrics["Compute elapsed time and throughput"]
ComputeMetrics --> ReturnSummary["Return BatchSummary"]
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

**Section sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

### Record Parsing and Feature Validation
- Required features: The backend requires every feature defined by the saved model. Missing columns cause a clear validation error.
- Dataset label: Recognized label column names include common variants such as label, class, attack, etc. Only one unambiguous match is accepted.
- Row mapping: For each row, the frontend’s sample mapper can validate numeric kinds, integer constraints, known categories, and missing value imputation rules. The backend relies on the frozen pipeline for final validation and rejection reasons.

Important notes:
- The frontend’s sample mapper is primarily for inspection and single-row prediction input preparation.
- The backend’s batch path trusts the frozen pipeline to enforce preprocessing constraints and reports detailed rejection reasons.

**Section sources**
- [batch.py:25-26](file://backend/batch.py#L25-L26)
- [batch.py:90-98](file://backend/batch.py#L90-L98)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

### API Call Batching Strategy
- The batch endpoint does not call the single-row `/predict` endpoint repeatedly. Instead, it calls the saved pipeline’s vectorized `predict` method on each chunk.
- If a chunk fails due to unsupported values, the implementation falls back to calling `predict` on individual rows to isolate the failing record and capture its rejection reason.
- This strategy balances throughput with diagnostic precision.

```mermaid
flowchart TD
Chunk["Process chunk"] --> TryVector["Try vector prediction"]
TryVector --> Success{"Success?"}
Success --> |Yes| Classify["Classify all rows in chunk"]
Success --> |No| RowByRow["Predict each row individually"]
RowByRow --> CaptureErrors["Capture rejection reasons"]
Classify --> MergeResults["Merge results"]
CaptureErrors --> MergeResults
```

**Diagram sources**
- [batch.py:168-189](file://backend/batch.py#L168-L189)

**Section sources**
- [batch.py:168-189](file://backend/batch.py#L168-L189)

### Progress Tracking System
- Elapsed time: The dashboard starts a timer when analysis begins and updates it periodically until the response arrives.
- Processing status: While analysing, the UI shows “Classifying records…” with the current elapsed duration.
- Completion metrics: After receiving the response, the dashboard displays total records, classified/rejected counts, processing time, and records per second.
- Estimated completion time: There is no server-provided ETA. The frontend shows elapsed time but does not compute an estimated completion time based on throughput.

Recommendations:
- To add estimated completion time, the frontend could use `summary.processing_seconds` and `summary.total_records` after the first chunk completes, assuming a steady-state throughput. Currently, this is not implemented.

**Section sources**
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [App.tsx:896-925](file://dashboard/src/App.tsx#L896-L925)
- [batch.py:147-158](file://backend/batch.py#L147-L158)

### Error Handling
- Malformed CSV:
  - Empty file: rejected early by the backend.
  - Unreadable CSV or parser errors: reported as validation errors.
  - Missing required features: reported as validation errors.
- Network and API failures:
  - Health checks indicate whether the backend is reachable and whether the model is loaded.
  - The dashboard handles non-OK responses and parses error details returned by the backend.
- Model preprocessing failures:
  - Unsupported or unseen category values produce rejected rows with the encoder’s reason.
  - The backend logs unexpected exceptions and returns appropriate HTTP statuses.

Error mapping:
- Size too large: HTTP 413.
- Invalid encoding: HTTP 422.
- Invalid CSV or missing features: HTTP 422.
- Model unavailable: HTTP 503.
- Unexpected backend errors: HTTP 500.

**Section sources**
- [main.py:57-62](file://backend/main.py#L57-L62)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:29-31](file://backend/batch.py#L29-L31)
- [batch.py:81-93](file://backend/batch.py#L81-L93)
- [batch.py:144-145](file://backend/batch.py#L144-L145)

### Performance Considerations and Memory Management
Backend:
- Chunk size: Fixed at 2000 rows per chunk to balance memory and throughput.
- Result truncation: Up to 20,000 result rows are retained in the response; additional rows are counted but not included.
- Rejection truncation: Up to 500 rejected rows are retained for diagnostics.
- Upload size limit: 50 MB enforced on the backend.

Frontend:
- Sample streaming: Reading a single row from a large CSV avoids loading the entire file into memory.
- Table display limit: Results table shows up to 200 rows even if more are available.
- Memory management: The streaming reader releases locks and cancels the stream after obtaining the requested row.

Optimization opportunities:
- Adjust chunk size based on dataset characteristics and available memory.
- Add server-side pagination or streaming responses for very large result sets.
- Implement client-side estimated completion time using observed throughput.

**Section sources**
- [batch.py:21-24](file://backend/batch.py#L21-L24)
- [batch.py:139-164](file://backend/batch.py#L139-L164)
- [batchTools.ts:39-40](file://dashboard/src/batchTools.ts#L39-L40)
- [csvTools.ts:103-144](file://dashboard/src/csvTools.ts#L103-L144)

## Dependency Analysis
The batch feature depends on several modules across frontend and backend.

```mermaid
graph LR
App["App.tsx<br/>BatchAnalysis UI"] --> Tools["batchTools.ts<br/>validation, formatting"]
App --> Csv["csvTools.ts<br/>streaming reader"]
App --> API["main.py<br>/predict/batch"]
API --> Batch["batch.py<br/>analyse_csv"]
Batch --> Model["model.py<br/>ModelArtifacts"]
```

**Diagram sources**
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:21-70](file://backend/model.py#L21-L70)

**Section sources**
- [App.tsx:781-800](file://dashboard/src/App.tsx#L781-L800)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:21-70](file://backend/model.py#L21-L70)

## Performance Considerations
- Use the default chunk size of 2000 for most datasets; increase cautiously if memory permits and latency improves.
- Avoid uploading files larger than 50 MB; split datasets if necessary.
- Prefer providing a recognized label column to enable dataset label tracking without ambiguity.
- Inspect samples using the streaming reader to validate schema and values before running full batch analysis.
- Monitor `records_per_second` and `processing_seconds` to understand throughput and identify regressions.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

- Selected file is empty or not a CSV:
  - Ensure the file has a `.csv` extension and contains data.
  - Validate with the streaming reader to confirm headers and row structure.

- Missing required model features:
  - Confirm the CSV includes all required feature columns expected by the saved model.
  - Align column names exactly with the model’s feature list.

- Unsupported feature values:
  - Check categorical fields against saved categories.
  - Review rejection reasons in the rejected rows table for exact preprocessing messages.

- Backend model unavailable:
  - Check the health endpoint and dashboard connection status.
  - Restart the backend if model artifacts cannot be loaded.

- Upload too large:
  - Reduce file size below 50 MB or split into multiple batches.

- Network or API errors:
  - Verify the backend is running and reachable.
  - Inspect dashboard error messages and backend logs for stack traces.

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [batch.py:81-93](file://backend/batch.py#L81-L93)
- [main.py:57-62](file://backend/main.py#L57-L62)
- [main.py:87-121](file://backend/main.py#L87-L121)

## Conclusion
The batch file processing system combines a robust backend pipeline with a responsive frontend. It validates inputs early, reads large files efficiently, isolates problematic records, and presents actionable metrics. For production-scale datasets, consider tuning chunk sizes, adding pagination or streaming responses, and implementing client-side ETA calculations. Always ensure CSV schemas match the saved model’s feature contract and provide a recognized label column when ground-truth tracking is desired.

[No sources needed since this section summarizes without analyzing specific files]