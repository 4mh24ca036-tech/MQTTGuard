# Batch Prediction Endpoint

<cite>
**Referenced Files in This Document**
- [main.py](file://backend/main.py)
- [batch.py](file://backend/batch.py)
- [model.py](file://backend/model.py)
- [test_batch.py](file://backend/tests/test_batch.py)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Endpoint Summary](#endpoint-summary)
3. [Request Format](#request-format)
4. [Response Structure](#response-structure)
5. [Error Responses](#error-responses)
6. [Batch Processing Flow](#batch-processing-flow)
7. [Performance and Memory Considerations](#performance-and-memory-considerations)
8. [Best Practices for Large CSV Uploads](#best-practices-for-large-csv-uploads)
9. [Examples](#examples)
10. [Conclusion](#conclusion)

## Introduction
The `/predict/batch` endpoint classifies every row of a feature CSV using the saved model pipeline. Unlike the single-row `/predict` endpoint, this batch endpoint accepts raw CSV text as the request body, validates required model features, optionally reads a dataset label column, and returns a `BatchSummary` with per-row results and aggregate statistics.

This documentation focuses on:
- POST method behavior for large CSV files
- File upload limits enforced by `MAX_UPLOAD_BYTES`
- UTF-8 text format requirements
- Request body and query parameter contract
- `BatchSummary` response structure
- Valid processing results and error responses
- Performance optimization strategies and memory management considerations

## Endpoint Summary
| Item | Description |
|---|---|
| Path | `/predict/batch` |
| Method | `POST` |
| Content type | Raw CSV text; clients typically set `Content-Type: text/csv` |
| Request body | Raw UTF-8 CSV bytes containing model feature columns |
| Query parameter | `file_name` (optional string used for reporting; defaults to `uploaded.csv`) |
| Success response | JSON object matching `BatchSummary` |
| Status codes | `200`, `413`, `422`, `500`, `503` |

The endpoint does not use multipart uploads. The entire CSV is sent as the raw HTTP request body so that the single-row `/predict` contract remains unchanged.

**Section sources**
- [main.py:87-121](file://backend/main.py#L87-L121)

## Request Format

### Raw CSV Body
The request body must be valid CSV text encoded as UTF-8. The server decodes the raw bytes using UTF-8 with BOM support, so a leading UTF-8 BOM is accepted but stripped before parsing.

Key requirements:
- The CSV must contain all required model feature columns defined by the saved model.
- Missing required feature columns cause a validation failure.
- Empty or unreadable CSV content is rejected.
- Non-UTF-8 byte sequences are rejected.

### Required Model Features
The batch processor reads the expected feature names from the loaded model artifacts. If any required feature column is missing from the CSV header, the request fails with a 422 error describing the missing features.

### Optional Label Column
If exactly one recognized label column is present, its name is recorded in the summary and each row’s dataset label is included in the result. Recognized label column names include:
- `label`
- `class`
- `class_name`
- `attack`
- `attack_type`
- `target`

If zero or more than one recognized label column is present, no label column is inferred and labels are not attached to rows.

### Query Parameter: `file_name`
The `file_name` query parameter is used only for reporting purposes. It becomes the `file_name` field in the `BatchSummary`. The server cleans the value by:
- Replacing backslashes with forward slashes
- Taking the base file name
- Trimming whitespace
- Limiting the length to 120 characters
- Falling back to `uploaded.csv` if the cleaned name is empty

**Section sources**
- [main.py:87-129](file://backend/main.py#L87-L129)
- [batch.py:25-26](file://backend/batch.py#L25-L26)
- [batch.py:71-98](file://backend/batch.py#L71-L98)

## Response Structure

### BatchSummary Fields
| Field | Type | Meaning |
|---|---|---|
| `file_name` | string | Cleaned file name supplied via the `file_name` query parameter |
| `total_records` | integer | Total number of data rows processed |
| `classified_records` | integer | Number of rows successfully classified |
| `rejected_records` | integer | Number of rows rejected by preprocessing or the model |
| `prediction_counts` | object | Count of each predicted class name across classified rows |
| `legitimate_records` | integer | Number of rows predicted as legitimate |
| `suspicious_records` | integer | Classified rows minus legitimate rows |
| `processing_seconds` | number | Rounded elapsed processing time in seconds |
| `records_per_second` | number | Total records divided by elapsed time |
| `label_column` | string or null | Detected label column name when unambiguous |
| `chunk_size` | integer | Chunk size used while reading the CSV |
| `records` | array | Per-row result entries, truncated if too large |
| `records_truncated` | boolean | Whether the full record list was larger than the result limit |
| `rejected` | array | Detailed rejection reasons, truncated if too many |
| `rejected_truncated` | boolean | Whether the rejection list was larger than the rejection limit |

### BatchRecord Fields
Each entry in `records` represents one uploaded row:
| Field | Type | Meaning |
|---|---|---|
| `row_number` | integer | One-based row number in the uploaded CSV |
| `dataset_label` | string or null | Optional label from the detected label column |
| `status` | string | Either `classified` or `rejected` |
| `prediction` | string or null | Predicted class name when classified |
| `class_id` | integer or null | Numeric class ID when classified |
| `rejection_reason` | string or null | Reason provided by preprocessing or the model when rejected |

### RejectedRecord Fields
Each entry in `rejected` describes a rejected row:
| Field | Type | Meaning |
|---|---|---|
| `row_number` | integer | One-based row number |
| `reason` | string | Human-readable rejection reason |

**Section sources**
- [batch.py:33-68](file://backend/batch.py#L33-L68)
- [batch.py:149-165](file://backend/batch.py#L149-L165)

## Error Responses

| Status Code | Condition | Behavior |
|---|---|---|
| `200` | Successful batch classification | Returns `BatchSummary` |
| `413` | Uploaded body exceeds `MAX_UPLOAD_BYTES` | Rejects the request before CSV parsing |
| `422` | Invalid CSV, missing features, non-UTF-8 body, or invalid CSV parsing | Returns a detail message explaining the validation failure |
| `500` | Unexpected batch processing failure | Logs the exception and returns a generic failure message |
| `503` | Saved model artifacts are unavailable | Returned when the application could not load the model during startup |

### 413 Payload Too Large
The endpoint checks the raw request body length against `MAX_UPLOAD_BYTES`. If the body is larger than the configured limit, it raises a 413 error with a message indicating the batch limit in megabytes.

### 422 Invalid CSV
A 422 response can occur for several reasons:
- The body cannot be decoded as UTF-8
- The CSV is empty
- The CSV cannot be parsed by the underlying parser
- Required model feature columns are missing
- A general CSV validation error occurs

### 500 Processing Failure
Any unexpected exception during batch prediction is logged and converted into a 500 response. This covers failures after successful upload and CSV validation.

### 503 Model Unavailable
If the model artifacts fail to load at application startup, the health and batch endpoints return 503 with a model-unavailable detail.

**Section sources**
- [main.py:94-121](file://backend/main.py#L94-L121)
- [batch.py:24](file://backend/batch.py#L24)
- [batch.py:81-93](file://backend/batch.py#L81-L93)
- [batch.py:144-145](file://backend/batch.py#L144-L145)

## Batch Processing Flow

```mermaid
sequenceDiagram
participant Client as "Client"
participant FastAPI as "FastAPI /predict/batch"
participant Batch as "analyse_csv"
participant Model as "ModelArtifacts"
Client->>FastAPI : "POST /predict/batch<br/>raw CSV body + file_name"
FastAPI->>FastAPI : "Check model artifacts available"
FastAPI->>FastAPI : "Read request body"
FastAPI->>FastAPI : "Validate body size <= MAX_UPLOAD_BYTES"
FastAPI->>FastAPI : "Decode body as UTF-8-sig"
FastAPI->>Batch : "analyse_csv(text, artifacts, file_name)"
Batch->>Batch : "Strip optional BOM"
Batch->>Batch : "Parse CSV header"
Batch->>Batch : "Validate required model features"
Batch->>Batch : "Detect optional label column"
Batch->>Model : "Predict chunks through pipeline"
Model-->>Batch : "Class predictions or rejection reasons"
Batch-->>FastAPI : "BatchSummary"
FastAPI-->>Client : "200 JSON BatchSummary"
```

**Diagram sources**
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [model.py:21-28](file://backend/model.py#L21-L28)

### Chunked Prediction Logic
The batch processor uses chunked CSV reading to avoid loading the entire dataset into memory at once. For each chunk:
1. Select only the required model feature columns.
2. Attempt batch prediction through the model pipeline.
3. If batch prediction fails, fall back to row-by-row prediction so individual rejections can be attributed correctly.
4. Record each row as either classified or rejected.
5. Accumulate prediction counts and statistics.

```mermaid
flowchart TD
Start(["Start analyse_csv"]) --> StripBOM["Strip UTF-8 BOM if present"]
StripBOM --> CheckEmpty{"CSV empty?"}
CheckEmpty --> |Yes| RaiseEmpty["Raise InvalidCsvError"]
CheckEmpty --> |No| ParseHeader["Parse CSV header"]
ParseHeader --> ValidateFeatures["Validate required model features"]
ValidateFeatures --> DetectLabel["Detect optional label column"]
DetectLabel --> ReadChunks["Read CSV in chunks"]
ReadChunks --> PredictChunk["Attempt batch prediction"]
PredictChunk --> ChunkSuccess{"Batch prediction succeeded?"}
ChunkSuccess --> |Yes| MapPredictions["Map predictions to class names and IDs"]
ChunkSuccess --> |No| RowFallback["Fall back to row-by-row prediction"]
RowFallback --> MapRowOutcome["Map outcome to classified or rejection reason"]
MapPredictions --> MapRowOutcome
MapRowOutcome --> Accumulate["Accumulate records and statistics"]
Accumulate --> MoreChunks{"More chunks?"}
MoreChunks --> |Yes| ReadChunks
MoreChunks --> |No| BuildSummary["Build BatchSummary"]
BuildSummary --> End(["Return BatchSummary"])
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

**Section sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

## Performance and Memory Considerations

### Upload Size Limit
`MAX_UPLOAD_BYTES` is set to 50 MB. Requests exceeding this limit are rejected early, preventing unnecessary parsing or model inference.

### Chunked CSV Reading
The batch processor reads the CSV in chunks rather than loading the entire file into memory. The default chunk size is 2,000 rows. This reduces peak memory usage while still allowing efficient batch prediction.

### Result Limits
To prevent excessively large responses:
- `MAX_RESULT_ROWS` limits the number of per-row records returned.
- `MAX_REJECTED_ROWS` limits the number of detailed rejection reasons returned.
- When limits are exceeded, the summary includes truncation flags (`records_truncated`, `rejected_truncated`).

### Prediction Strategy
Batch prediction is attempted first for performance. If the frozen preprocessing rejects an entire chunk, the processor falls back to row-by-row prediction so that each rejected row can be reported individually.

### Throughput Metrics
The response includes:
- `processing_seconds`: total elapsed time rounded to three decimal places
- `records_per_second`: throughput estimate based on total records and elapsed time

These metrics help evaluate whether the current chunk size, dataset size, or system resources need adjustment.

**Section sources**
- [batch.py:21-24](file://backend/batch.py#L21-L24)
- [batch.py:108-143](file://backend/batch.py#L108-L143)
- [batch.py:147-165](file://backend/batch.py#L147-L165)
- [batch.py:168-189](file://backend/batch.py#L168-L189)

## Best Practices for Large CSV Uploads

### Prepare Correct Headers
Ensure the CSV contains exactly the feature columns required by the saved model. Missing columns will produce a 422 error.

### Use UTF-8 Encoding
Save or export the CSV as UTF-8. A UTF-8 BOM is supported, but other encodings will cause a 422 decoding error.

### Keep Rows Well-Formed
Avoid malformed CSV rows, embedded newlines without proper quoting, or inconsistent column counts. These can trigger CSV parsing errors.

### Include a Single Label Column When Possible
If you want dataset labels attached to rows, include exactly one recognized label column such as `target`, `label`, or `class_name`. Ambiguous or multiple label columns disable automatic label detection.

### Respect the 50 MB Upload Limit
Split datasets larger than 50 MB into multiple files or reduce the number of rows per upload.

### Monitor Truncation Flags
If `records_truncated` or `rejected_truncated` is true, the response contains only part of the full result. Use these flags to detect incomplete traces and adjust client-side handling accordingly.

### Handle Rejections Gracefully
Rejected rows are not silently dropped. Inspect `rejected` and `rejection_reason` to understand preprocessing or model constraints, such as unseen categories or unsupported feature values.

**Section sources**
- [batch.py:21-26](file://backend/batch.py#L21-L26)
- [batch.py:81-98](file://backend/batch.py#L81-L98)
- [batch.py:117-140](file://backend/batch.py#L117-L140)
- [batch.py:162-164](file://backend/batch.py#L162-L164)

## Examples

### Valid CSV Format
A valid CSV should include:
- A header row with all required model feature columns
- One or more data rows
- Optionally, one recognized label column

Example header pattern:
```
feature_a,feature_b,target
```

Example data pattern:
```
1,x,flood
2,y,legitimate
3,z,bruteforce
```

The tests demonstrate:
- Successful classification of multiple rows
- Rejection of rows with invalid or unseen feature values
- Detection of a single label column
- Handling of missing required features
- Handling of empty uploads

**Section sources**
- [test_batch.py:44-45](file://backend/tests/test_batch.py#L44-L45)
- [test_batch.py:55-71](file://backend/tests/test_batch.py#L55-L71)
- [test_batch.py:74-90](file://backend/tests/test_batch.py#L74-L90)
- [test_batch.py:93-101](file://backend/tests/test_batch.py#L93-L101)
- [test_batch.py:127-134](file://backend/tests/test_batch.py#L127-L134)

### Valid Batch Processing Result
A successful response includes:
- Aggregate counts for total, classified, and rejected records
- Prediction counts per class
- Legitimate and suspicious record counts
- Per-row records with status, prediction, and optional dataset label
- Truncation flags when result limits are exceeded

Tests verify:
- All records are counted even when the result list is truncated
- Row numbers remain contiguous across chunks
- Rejected rows appear both in `records` and in `rejected`
- The summary serializes to JSON and deserializes back to `BatchSummary`

**Section sources**
- [test_batch.py:151-164](file://backend/tests/test_batch.py#L151-L164)
- [test_batch.py:167-182](file://backend/tests/test_batch.py#L167-L182)
- [test_batch.py:231-235](file://backend/tests/test_batch.py#L231-L235)

### Error Response Examples

#### Oversized File (413)
When the raw request body exceeds `MAX_UPLOAD_BYTES`, the endpoint returns a 413 error with a message indicating the batch limit.

#### Invalid CSV Format (422)
Possible causes include:
- Non-UTF-8 encoding
- Empty file
- Unreadable CSV
- Missing required model features

#### Processing Failure (500)
Unexpected exceptions during batch prediction are logged and converted into a 500 response.

**Section sources**
- [main.py:99-121](file://backend/main.py#L99-L121)
- [batch.py:81-93](file://backend/batch.py#L81-L93)
- [batch.py:144-145](file://backend/batch.py#L144-L145)

## Conclusion
The `/predict/batch` endpoint provides a robust way to classify large CSV datasets using the saved model. It enforces strict input validation, supports optional label columns, reports per-row outcomes, and returns aggregate statistics. For large datasets, respect the 50 MB upload limit, ensure UTF-8 encoding and correct headers, monitor truncation flags, and handle rejected rows explicitly. The chunked processing design balances performance and memory usage while preserving traceability for every uploaded row.