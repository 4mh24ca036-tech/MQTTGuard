# Training Workflow

<cite>
**Referenced Files in This Document**   
- [train_rf.py](file://models/mqtt_rf_source/train_rf.py)
- [preprocessing.py](file://models/mqtt_rf_source/preprocessing.py)
- [train_rf_class_weighted.py](file://experiments/train_rf_class_weighted.py)
- [model.py](file://backend/model.py)
- [batch.py](file://backend/batch.py)
- [test_batch.py](file://backend/tests/test_batch.py)
- [evaluate_api.py](file://evaluate_api.py)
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
This document explains the complete training workflow from raw CSV ingestion through model serialization, with a focus on reproducibility, dataset integrity, memory-efficient processing, and result interpretation. The system trains an unbalanced Random Forest baseline over six MQTT-related datasets, then serializes a frozen preprocessing-and-model pipeline for prediction. A separate experiment script validates exact baseline inputs using SHA256 checksums, manifest verification, and saved split indices before encoding data into memory-mapped arrays and training a class-weighted comparison model. The backend provides batch CSV classification against the frozen model and evaluation utilities for monitoring API predictions.

## Project Structure
The relevant parts of the repository are organized around three layers:

- **Baseline training layer**: prepares raw CSVs, computes global category encodings, materializes encoded features on disk, splits rows deterministically, trains a Random Forest, and serializes artifacts.
- **Experiment validation layer**: performs preflight checks against the baseline manifest, verifies dataset identity, loads exact train/test indices, and re-encodes data in the same order to compare a modified model parameter.
- **Prediction and evaluation layer**: loads the frozen pipeline, validates feature contracts, performs chunk-based batch classification, and evaluates a running API endpoint against sampled CSV rows.

```mermaid
graph TB
RawCSV["Raw CSV datasets<br/>Data/CSV"] --> BaselineTrain["Baseline training<br/>train_rf.py"]
BaselineTrain --> Artifacts["Serialized artifacts<br/>features.json, label_mapping.json,<br/>frozen_pipeline.joblib,<br/>split_indices.npz,<br/>dataset_manifest.json"]
Artifacts --> ExperimentPreflight["Exact-baseline preflight<br/>train_rf_class_weighted.py"]
ExperimentPreflight --> ExperimentTraining["Class-weighted experiment<br/>train_rf_class_weighted.py"]
Artifacts --> BackendModel["Frozen model loader<br/>model.py"]
BackendModel --> BatchAPI["Batch CSV classifier<br/>batch.py"]
BackendModel --> APIClassifier["Single-row predictor<br/>model.predict_class()"]
Evaluation["API evaluation<br/>evaluate_api.py"] --> APIClassifier
```

**Diagram sources**
- [train_rf.py:105-283](file://models/mqtt_rf_source/train_rf.py#L105-L283)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

**Section sources**
- [train_rf.py:105-283](file://models/mqtt_rf_source/train_rf.py#L105-L283)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Core Components
- **Baseline trainer**: reads six source CSVs, fills missing values, converts selected columns to categorical codes, writes encoded features to a NumPy memory-mapped file, shuffles and splits rows, trains a Random Forest, computes metrics, and saves a frozen pipeline plus metadata.
- **Preflight validator**: loads baseline manifests and configuration, verifies feature lists, label mapping, source concatenation order, split index counts and ranges, and SHA256 checksums of every source CSV.
- **Memory-mapped encoder**: maps each source row to its exact position in the saved train or test array, reads CSVs in batches, transforms them with the frozen category encoder, and writes directly into disk-backed matrices.
- **Frozen model loader**: loads `features.json`, `label_mapping.json`, and `frozen_pipeline.joblib`, validates their contract, and exposes single-row prediction.
- **Batch classifier**: reads uploaded CSV text in chunks, predicts per row, reports classified and rejected records, and returns a structured summary.
- **API evaluator**: samples rows from each dataset, sends them to a running prediction API, and produces per-class precision, recall, F1, accuracy, and balanced accuracy.

**Section sources**
- [train_rf.py:137-257](file://models/mqtt_rf_source/train_rf.py#L137-L257)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [model.py:34-117](file://backend/model.py#L34-L117)
- [batch.py:71-205](file://backend/batch.py#L71-L205)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Architecture Overview
The training workflow is intentionally deterministic and auditable. It separates data preparation, splitting, model fitting, serialization, and post-run verification.

```mermaid
sequenceDiagram
participant CLI as "CLI"
participant Trainer as "train_rf.py"
participant Preproc as "preprocessing.py"
participant Disk as "Encoded files and artifacts"
participant Experiment as "train_rf_class_weighted.py"
participant Backend as "model.py + batch.py"
participant Evaluator as "evaluate_api.py"
CLI->>Trainer : Run baseline training
Trainer->>Preproc : Load FEATURES, SOURCES, CLASSES, SEED
Trainer->>Disk : Write dataset_manifest.json, run_config.json, features.json, label_mapping.json
Trainer->>Disk : Write split_indices.npz
Trainer->>Disk : Train RandomForestClassifier and save frozen_pipeline.joblib
Trainer-->>CLI : COMPLETE with metrics and plots
CLI->>Experiment : Validate exact baseline
Experiment->>Disk : Read dataset_manifest.json, run_config.json, split_indices.npz
Experiment->>Disk : Verify SHA256 of each source CSV
Experiment->>Disk : Encode train/test matrices via memmap
Experiment-->>CLI : Compare class-weighted model against baseline
CLI->>Backend : Upload CSV for batch classification
Backend->>Disk : Load frozen_pipeline.joblib and metadata
Backend-->>CLI : Return classified/rejected records and summary
CLI->>Evaluator : Evaluate running API
Evaluator->>Backend : Send sampled feature rows
Evaluator-->>CLI : Save classification report and confusion matrix
```

**Diagram sources**
- [train_rf.py:105-283](file://models/mqtt_rf_source/train_rf.py#L105-L283)
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)
- [model.py:34-117](file://backend/model.py#L34-L117)
- [batch.py:71-205](file://backend/batch.py#L71-L205)
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Detailed Component Analysis

### Preflight Validation System
The preflight system ensures that any comparison against the baseline uses exactly the same data, preprocessing contract, and split partition.

Key validations include:
- Feature list length and uniqueness.
- Label mapping order matching baseline classes.
- Source concatenation order preserved.
- Presence and schema of `split_indices.npz`.
- Manifest file names and labels match expected sources.
- Missing source files detected early.
- File size and SHA256 checksum compared against the manifest.
- Total row count matches configuration.
- Train and test indices form an exact, non-negative partition of all rows.
- Saved preprocessing artifact fields match `features.json` and `CLASSES`.

```mermaid
flowchart TD
Start(["Start preflight"]) --> LoadManifest["Load dataset_manifest.json and run_config.json"]
LoadManifest --> LoadMetadata["Load features.json and label_mapping.json"]
LoadMetadata --> CheckFeatures["Validate 33 unique feature names"]
CheckFeatures --> CheckLabels["Validate label mapping equals baseline classes"]
CheckLabels --> CheckOrder["Validate source concatenation order"]
CheckOrder --> LoadSplit["Load split_indices.npz"]
LoadSplit --> ValidateSplit["Validate train/test arrays, sizes, and ranges"]
ValidateSplit --> IterateSources["Iterate expected source CSVs"]
IterateSources --> CheckMissing{"File present?"}
CheckMissing --> |No| RecordMissing["Record missing file and expected hash"]
CheckMissing --> |Yes| ComputeHash["Compute SHA256 and compare bytes/hash"]
ComputeHash --> RecordVerified["Record verified file"]
RecordMissing --> NextSource["Next source"]
RecordVerified --> NextSource
NextSource --> AllSources{"All sources checked?"}
AllSources --> |No| IterateSources
AllSources --> |Yes| CheckTotalRows["Verify total rows and split partition"]
CheckTotalRows --> CheckPreproc["Validate preprocessing.joblib fields"]
CheckPreproc --> Pass(["Preflight passed"])
```

**Diagram sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

### Memory-Mapped Array Processing for Large Datasets
Both the baseline trainer and the experiment use disk-backed arrays to avoid loading the full encoded dataset into RAM at once.

- The baseline trainer creates a single memory-mapped array for all rows, fills it by source, flushes it, then slices train/test indices.
- The experiment creates separate memory-mapped arrays for train and test, writes only the rows assigned to each split, and deletes temporary files after successful completion.

Important characteristics:
- Data type is `float32` for encoded category codes.
- Shape is `(number_of_rows, number_of_features)`.
- Writes are flushed before training.
- Temporary `.tmp` files are cleaned up on success or failure paths.

```mermaid
flowchart TD
Entry(["Encode source chunks"]) --> CreateMemmaps["Create train/test memmap files"]
CreateMemmaps --> PositionLookup["Build position lookup for train/test indices"]
PositionLookup --> ReadCSV["Read CSV in batches"]
ReadCSV --> Transform["Transform with FrozenCategoryEncoder"]
Transform --> AssignSplit["Assign encoded rows to train or test positions"]
AssignSplit --> Flush["Flush memmaps"]
Flush --> Cleanup["Delete temporary files"]
Cleanup --> Exit(["Return train/test matrices"])
```

**Diagram sources**
- [train_rf.py:165-183](file://models/mqtt_rf_source/train_rf.py#L165-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

**Section sources**
- [train_rf.py:165-183](file://models/mqtt_rf_source/train_rf.py#L165-L183)
- [train_rf_class_weighted.py:168-263](file://experiments/train_rf_class_weighted.py#L168-L263)

### Chunk-Based CSV Reading with Batch Processing
The batch classifier processes uploaded CSV text without loading the entire file into memory.

Processing steps:
- Strip optional UTF-8 BOM.
- Reject empty uploads.
- Read header first to validate required model features.
- Detect a single unambiguous label column if present.
- Use pandas chunked reading with a configurable chunk size.
- Predict in bulk when possible; fall back to row-by-row prediction when a chunk fails.
- Track row numbers, dataset labels, predicted classes, rejection reasons, and truncation flags.

```mermaid
flowchart TD
Start(["analyse_csv"]) --> StripBOM["Strip UTF-8 BOM"]
StripBOM --> EmptyCheck{"Content empty?"}
EmptyCheck --> |Yes| ErrorEmpty["Raise InvalidCsvError"]
EmptyCheck --> |No| ReadHeader["Read header with nrows=0"]
ReadHeader --> ValidateFeatures["Check required model features"]
ValidateFeatures --> DetectLabel["Detect label column"]
DetectLabel --> ChunkReader["Create chunked CSV reader"]
ChunkReader --> PredictChunk["Predict chunk"]
PredictChunk --> ChunkFail{"Chunk failed?"}
ChunkFail --> |Yes| RowFallback["Fall back to row-by-row prediction"]
ChunkFail --> |No| BuildRecords["Build BatchRecord entries"]
RowFallback --> BuildRecords
BuildRecords --> UpdateCounts["Update totals and prediction counts"]
UpdateCounts --> MoreChunks{"More chunks?"}
MoreChunks --> |Yes| ChunkReader
MoreChunks --> |No| Summary["Return BatchSummary"]
```

**Diagram sources**
- [batch.py:71-165](file://backend/batch.py#L71-L165)
- [batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [batch.py:71-205](file://backend/batch.py#L71-L205)
- [test_batch.py:55-235](file://backend/tests/test_batch.py#L55-L235)

### Position Mapping System for Exact Baseline Split Ordering
The experiment script preserves the exact ordering used by the baseline by mapping each original row index to its position in either the train or test matrix.

Mechanism:
- Load saved `train_index` and `test_index` arrays.
- Create a position lookup array initialized to a sentinel value.
- Map positive indices to train positions.
- Map negative indices to test positions using a signed convention.
- For each source CSV, compute global row offsets and assign encoded rows to the correct position.
- Validate that parsed row counts and split sizes match expectations.

```mermaid
flowchart TD
Start(["Position mapping"]) --> LoadIndices["Load train/test indices"]
LoadIndices --> InitLookup["Initialize position lookup with sentinel"]
InitLookup --> MapTrain["Map train indices to forward positions"]
MapTrain --> MapTest["Map test indices to negative positions"]
MapTest --> IterateSources["Iterate sources with offset"]
IterateSources --> SlicePositions["Slice position_lookup for current chunk"]
SlicePositions --> EncodeAndWrite["Encode and write to train/test memmap"]
EncodeAndWrite --> ValidateCounts["Validate row counts and split sizes"]
ValidateCounts --> Done(["Position mapping complete"])
```

**Diagram sources**
- [train_rf_class_weighted.py:197-256](file://experiments/train_rf_class_weighted.py#L197-L256)

**Section sources**
- [train_rf_class_weighted.py:197-256](file://experiments/train_rf_class_weighted.py#L197-L256)

### Staging Directory Approach, Temporary File Cleanup, and Error Recovery
The experiment uses a temporary staging directory under the output root for atomic operations.

- A `tempfile.TemporaryDirectory` is created inside the experiment output root.
- All intermediate artifacts, including encoded matrices and serialized models, are written to the staging directory.
- On success, the staging directory is atomically moved to the final run directory.
- On failure, temporary `.tmp` files are deleted and exceptions are raised.
- The baseline trainer also deletes the encoded scratch file after successful completion and updates status JSON on both success and failure.

```mermaid
flowchart TD
Start(["Experiment main"]) --> TempDir["Create temporary staging directory"]
TempDir --> Encode["Encode train/test matrices"]
Encode --> TrainModel["Train Random Forest"]
TrainModel --> Serialize["Serialize model and pipeline"]
Serialize --> MoveStaging["Atomically move staging to final directory"]
MoveStaging --> Success(["Success"])
Serialize --> Failure{"Exception?"}
Failure --> |Yes| Cleanup["Flush memmaps, delete temp files, raise error"]
Cleanup --> Fail(["Failure"])
```

**Diagram sources**
- [train_rf_class_weighted.py:311-478](file://experiments/train_rf_class_weighted.py#L311-L478)
- [train_rf.py:254-283](file://models/mqtt_rf_source/train_rf.py#L254-L283)

**Section sources**
- [train_rf_class_weighted.py:311-478](file://experiments/train_rf_class_weighted.py#L311-L478)
- [train_rf.py:254-283](file://models/mqtt_rf_source/train_rf.py#L254-L283)

### Baseline Training and Model Serialization
The baseline training script performs end-to-end training and serialization.

Key steps:
- Validate raw CSV headers and required features.
- Read only retained columns, fill missing values with zero, and convert to categorical codes.
- Persist dataset manifest with file path, label, row count, byte size, modification time, SHA256, and original dtypes.
- Write encoded features to a memory-mapped file.
- Shuffle and split rows deterministically using seed 7.
- Save split indices, feature list, label mapping, preprocessing artifacts, and run configuration.
- Train Random Forest, compute confusion matrix and classification report.
- Serialize both the standalone model and the full pipeline.
- Verify serialization by reloading and comparing predictions.
- Copy preprocessing scripts and dependency versions.
- Generate plots and a results markdown file.
- Update status JSON and clean up temporary encoded data.

```mermaid
classDiagram
class BaselineTrainer {
+find_root(data_root)
+sha256(path)
+main()
-save_json(path, obj)
-make_plots(out, matrix, report, metrics)
}
class PreprocessingContract {
+FEATURES : list[str]
+SOURCES : list[tuple]
+CLASSES : list[str]
+SEED : int
}
class FrozenCategoryEncoder {
+categories : dict
+fit(X, y)
+transform(X) ndarray
}
class SerializedArtifacts {
+features.json
+label_mapping.json
+preprocessing.joblib
+split_indices.npz
+frozen_pipeline.joblib
+dataset_manifest.json
+run_config.json
+metrics.json
+classification_report.json
+confusion_matrix.csv
}
BaselineTrainer --> PreprocessingContract : "uses"
BaselineTrainer --> FrozenCategoryEncoder : "creates"
BaselineTrainer --> SerializedArtifacts : "writes"
```

**Diagram sources**
- [train_rf.py:105-283](file://models/mqtt_rf_source/train_rf.py#L105-L283)
- [preprocessing.py:6-25](file://models/mqtt_rf_source/preprocessing.py#L6-L25)
- [preprocessing.py:28-78](file://models/mqtt_rf_source/preprocessing.py#L28-L78)

**Section sources**
- [train_rf.py:105-283](file://models/mqtt_rf_source/train_rf.py#L105-L283)
- [preprocessing.py:6-78](file://models/mqtt_rf_source/preprocessing.py#L6-L78)

### Frozen Model Loading and Single-Row Prediction
The backend model loader loads already-trained artifacts and enforces a strict feature contract.

Validation rules:
- Model directory must exist.
- `features.json` must contain unique, non-empty strings.
- `label_mapping.json` must map string class names to integer IDs.
- The loaded pipeline must expose a callable `predict` method.
- Incoming feature objects must contain all required features.
- Feature values must be strings, integers, floats, booleans, or null.
- Float values must be finite.
- Extra request fields are ignored.

Prediction flow:
- Build a feature row using only the saved feature names.
- Wrap it in a pandas DataFrame.
- Call the pipeline’s `predict`.
- Normalize the returned class ID to Python `int`.
- Resolve the class name from `label_mapping.json`.

```mermaid
sequenceDiagram
participant Client as "Caller"
participant Loader as "load_artifacts()"
participant Validator as "predict_class()"
participant Pipeline as "frozen_pipeline.joblib"
Client->>Loader : Load model directory
Loader-->>Client : ModelArtifacts(pipeline, features, label_mapping)
Client->>Validator : predict_class(artifacts, feature_values)
Validator->>Validator : Validate required features and types
Validator->>Pipeline : predict(DataFrame([row]))
Pipeline-->>Validator : class_id
Validator->>Validator : Resolve class_name from label_mapping
Validator-->>Client : (class_name, class_id)
```

**Diagram sources**
- [model.py:34-117](file://backend/model.py#L34-L117)

**Section sources**
- [model.py:34-117](file://backend/model.py#L34-L117)

### Batch CSV Classification and Row-Level Reporting
The batch classifier guarantees that every uploaded record is either classified or explicitly rejected.

Highlights:
- Uploaded CSVs are validated against the model’s required features.
- Label columns are accepted only when unambiguous.
- Chunked prediction improves throughput but falls back to row-level prediction when needed.
- Rejection reasons preserve the encoder’s error message.
- Result summaries include counts, timing, throughput, truncation flags, and per-row details.

Tests verify:
- Every record is reported.
- Rejected rows carry rejection reasons.
- Missing required features cause validation errors.
- Empty uploads are rejected.
- Row numbers remain contiguous across chunks.
- Batch results match single-row predictions for real samples.

**Section sources**
- [batch.py:71-205](file://backend/batch.py#L71-L205)
- [test_batch.py:55-235](file://backend/tests/test_batch.py#L55-L235)

### API Evaluation Against Sampled Datasets
The evaluation script exercises a running prediction API using small, reproducible samples from each dataset.

Workflow:
- Load the saved feature list and validate its contract.
- Read each dataset CSV.
- Sample a fixed number of rows using a deterministic seed.
- Fill missing values according to the saved preprocessing behavior.
- Convert feature values to JSON-safe scalars.
- Send each row to `/predict`.
- Record expected label, prediction, status, and error.
- Compute per-class precision, recall, F1, support, overall accuracy, macro F1, and balanced accuracy.
- Save predictions, confusion matrix, classification report, and evaluation summary.

Important caveat: this is a small sample evaluation and does not replace the held-out test-set evaluation produced during training.

**Section sources**
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Dependency Analysis
The training and prediction components have clear separation of responsibilities:

- `train_rf.py` depends on `preprocessing.py` for feature definitions, source order, class order, and the frozen category encoder.
- `train_rf_class_weighted.py` imports baseline preprocessing contracts and artifacts to enforce exact baseline compatibility.
- `model.py` loads serialized artifacts and exposes prediction helpers.
- `batch.py` depends on `model.py` for artifacts and uses pandas for chunked CSV processing.
- `evaluate_api.py` depends on the running API and the saved feature list.

```mermaid
graph LR
Preprocessing["preprocessing.py"] --> BaselineTrain["train_rf.py"]
BaselineTrain --> Artifacts["Serialized artifacts"]
Artifacts --> Experiment["train_rf_class_weighted.py"]
Artifacts --> BackendModel["model.py"]
BackendModel --> Batch["batch.py"]
BackendModel --> Evaluator["evaluate_api.py"]
```

**Diagram sources**
- [train_rf.py:29-31](file://models/mqtt_rf_source/train_rf.py#L29-L31)
- [train_rf_class_weighted.py:57-65](file://experiments/train_rf_class_weighted.py#L57-L65)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:18-18](file://backend/batch.py#L18-L18)
- [evaluate_api.py:54-65](file://evaluate_api.py#L54-L65)

**Section sources**
- [train_rf.py:29-31](file://models/mqtt_rf_source/train_rf.py#L29-L31)
- [train_rf_class_weighted.py:57-65](file://experiments/train_rf_class_weighted.py#L57-L65)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [batch.py:18-18](file://backend/batch.py#L18-L18)
- [evaluate_api.py:54-65](file://evaluate_api.py#L54-L65)

## Performance Considerations
- **Memory efficiency**: Encoded features are stored in `float32` memory-mapped arrays rather than fully resident NumPy arrays. This reduces peak RAM usage during large dataset processing.
- **Chunked I/O**: Both baseline and experiment code read CSVs in chunks, while the batch classifier reads uploaded CSVs in configurable chunks.
- **Throughput limits**: The batch classifier caps result rows and rejected rows to prevent oversized responses.
- **Training cost**: Random Forest training can be expensive; timing measures fit and predict separately from data preparation.
- **Disk usage**: Temporary encoded matrices and serialized pipelines consume disk space; cleanup routines remove temporary files after success or failure.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Preflight Failures
Common causes:
- Missing source CSV files.
- SHA256 mismatch indicating changed or corrupted data.
- Feature list length or content not matching the baseline contract.
- Label mapping order not matching baseline classes.
- Missing or invalid `split_indices.npz`.
- Train/test index counts not matching configuration.
- Indices outside valid row ranges or not forming an exact partition.

Resolution steps:
- Restore the exact source CSVs recorded in `dataset_manifest.json`.
- Do not modify raw CSVs unless you regenerate the baseline artifacts.
- Ensure `split_indices.npz` exists and contains `train` and `test` arrays.
- Verify that `features.json` has exactly 33 unique feature names.
- Confirm that `label_mapping.json` maps baseline classes to integers in the expected order.

**Section sources**
- [train_rf_class_weighted.py:57-165](file://experiments/train_rf_class_weighted.py#L57-L165)

### Batch Classification Errors
Common causes:
- Empty upload.
- CSV not readable as text.
- Missing required model features.
- Unseen categories in frozen preprocessing.
- Non-finite float feature values.
- Missing feature values in single-row prediction.

Resolution steps:
- Ensure the uploaded CSV contains all required model features.
- Keep label columns unambiguous if present.
- Treat rejected rows as diagnostic output rather than dropped records.
- Match the preprocessing expectation: missing values should be handled consistently with the saved pipeline.

**Section sources**
- [batch.py:71-205](file://backend/batch.py#L71-L205)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [test_batch.py:74-187](file://backend/tests/test_batch.py#L74-L187)

### API Evaluation Issues
Common causes:
- Running API unavailable or returning unexpected responses.
- CSV missing required features.
- Unsupported feature value types.
- Non-finite numeric values.
- Small sample size limiting statistical confidence.

Resolution steps:
- Verify the API URL and server availability.
- Inspect `predictions.csv` and `classification_report.txt` for per-row status and errors.
- Remember that API errors and invalid records count as incorrect predictions for their expected class.
- Treat results as a quick sanity check, not a replacement for the held-out test evaluation.

**Section sources**
- [evaluate_api.py:113-304](file://evaluate_api.py#L113-L304)

## Conclusion
The training workflow prioritizes reproducibility and auditability. It validates dataset identity with SHA256 checksums, preserves exact baseline split ordering through saved indices, and uses memory-mapped arrays to handle large datasets efficiently. The baseline produces a frozen preprocessing-and-model pipeline, while the experiment script enforces exact baseline compatibility before training a class-weighted comparison. The backend provides robust batch classification with row-level diagnostics, and the evaluation script offers a practical way to monitor a running API. Users should interpret classification reports carefully, compare results against baseline metrics, and treat small-sample evaluations as complementary signals rather than definitive proof of detection performance.

[No sources needed since this section summarizes without analyzing specific files]