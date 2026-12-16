# Troubleshooting & Maintenance

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/model.py](file://backend/model.py)
- [backend/batch.py](file://backend/batch.py)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/src/batchTools.ts](file://dashboard/src/batchTools.ts)
- [dashboard/src/csvTools.ts](file://dashboard/src/csvTools.ts)
- [dashboard/src/modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [evaluate_api.py](file://evaluate_api.py)
- [test_prediction.py](file://test_prediction.py)
- [mosquitto-test.conf](file://mosquitto-test.conf)
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json)
- [models/rf_baseline_seed7/20261015_151127/run_config.json](file://models/rf_baseline_seed7/20261015_151127/run_config.json)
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
9. [Maintenance Procedures](#maintenance-procedures)
10. [Backup and Recovery Strategy](#backup-and-recovery-strategy)
11. [Capacity Planning and Scaling](#capacity-planning-and-scaling)
12. [Runbooks](#runbooks)
13. [Conclusion](#conclusion)

## Introduction
This document provides operational troubleshooting, maintenance, performance profiling, and incident response guidance for MQTTGuard. It focuses on the prediction API, batch classification, feature extraction from PCAP files, dashboard diagnostics, model artifacts, and external dependencies such as TShark and Mosquitto. The goal is to help operators quickly identify deployment issues, diagnose performance regressions, perform safe model updates, and restore service after failures.

MQTTGuard exposes a FastAPI prediction service that loads a frozen Random Forest pipeline and metadata, validates incoming feature vectors, and returns predicted traffic classes. A React dashboard provides live health checks, single-row prediction input, batch CSV analysis, and evaluation visualization. Feature extraction uses TShark to produce the exact 33 features expected by the saved model.

## Project Structure
The repository is organized into clear operational layers:

- Backend API: FastAPI application with health, single-row prediction, and batch endpoints.
- Model layer: Artifact loading, schema validation, and inference helpers.
- Batch processing: Chunked CSV classification with rejection tracing.
- Feature extraction: TShark-based PCAP-to-CSV conversion producing the required 33 features.
- Dashboard: Health monitoring, prediction console, batch results, and evaluation views.
- Evaluation scripts: Sampled API evaluation and manual prediction tests.
- Model artifacts: Saved pipeline, feature list, label mapping, and training configuration.
- External configuration: Mosquitto test broker configuration.

```mermaid
graph TB
Client["Client or Dashboard"] --> API["FastAPI Application<br/>/health, /predict, /predict/batch"]
API --> ModelLayer["Model Artifacts Loader<br/>features.json, label_mapping.json, pipeline"]
API --> BatchProcessor["Batch CSV Classifier<br/>chunked prediction + rejection tracing"]
Client --> Dashboard["React Dashboard<br/>Health, Prediction, Batch, Performance"]
Extractor["Feature Extraction Engine<br/>TShark → CSV"] --> Data["PCAP/PCAPNG Files"]
Data --> Extractor
Extractor --> CSV["Extracted Feature CSV"]
CSV --> Dashboard
CSV --> API
```

**Diagram sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)

**Section sources**
- [backend/main.py:1-133](file://backend/main.py#L1-L133)
- [backend/model.py:1-118](file://backend/model.py#L1-L118)
- [backend/batch.py:1-206](file://backend/batch.py#L1-L206)
- [src/feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [dashboard/src/App.tsx:1-800](file://dashboard/src/App.tsx#L1-L800)

## Core Components
- Prediction API: Loads model artifacts at startup, exposes `/health`, `/predict`, and `/predict/batch`.
- Model Artifacts: Reads `features.json`, `label_mapping.json`, and a serialized pipeline; validates structure before use.
- Batch Processor: Classifies CSV rows in chunks, records per-row outcomes, and reports rejected rows with reasons.
- Feature Extractor: Runs TShark against PCAP files, parses output, validates columns, and writes CSV compatible with the model.
- Dashboard: Polls `/health`, builds prediction payloads, uploads batch CSVs, and visualizes results and metrics.
- Evaluation Script: Samples datasets, calls `/predict`, computes confusion matrix and summary metrics.

Key responsibilities:
- Keep model loading separate from request handling so health remains observable even if the model fails.
- Enforce strict feature contracts: exactly 33 named features, finite numeric values, and supported categories.
- Preserve backward compatibility with the existing preprocessing pipeline and category vocabulary.

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)
- [backend/model.py:34-117](file://backend/model.py#L34-L117)
- [backend/batch.py:71-196](file://backend/batch.py#L71-L196)
- [src/feature_extractor.py:33-380](file://src/feature_extractor.py#L33-L380)
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [evaluate_api.py:35-103](file://evaluate_api.py#L35-L103)

## Architecture Overview
The system follows a layered architecture:

- Presentation layer: Dashboard UI for health, single-row prediction, batch analysis, and evaluation.
- API layer: FastAPI routes for health, single-row prediction, and batch classification.
- Processing layer: Model artifact loader and batch classifier.
- Data layer: Saved model artifacts and extracted feature CSVs.
- External tools: TShark for packet parsing; optional Mosquitto broker for MQTT traffic capture.

```mermaid
sequenceDiagram
participant Browser as "Dashboard"
participant API as "FastAPI App"
participant Model as "ModelArtifacts"
participant Pipeline as "Saved Pipeline"
participant Batch as "Batch Classifier"
participant TShark as "TShark"
Browser->>API : GET /health
API->>Model : load_artifacts()
Model-->>API : artifacts or None
API-->>Browser : {status, model_loaded}
Browser->>API : POST /predict {features}
API->>Model : predict_class(artifacts, features)
Model->>Pipeline : predict(row)
Pipeline-->>Model : class_id
Model-->>API : (class_name, class_id)
API-->>Browser : {prediction, class_id}
Browser->>API : POST /predict/batch (CSV body)
API->>Batch : analyse_csv(text, artifacts)
Batch->>Pipeline : predict(chunk)
Pipeline-->>Batch : predictions
Batch-->>API : BatchSummary
API-->>Browser : BatchSummary
```

**Diagram sources**
- [backend/main.py:57-121](file://backend/main.py#L57-L121)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/batch.py:71-196](file://backend/batch.py#L71-L196)

## Detailed Component Analysis

### Prediction API Lifecycle and Error Handling
The FastAPI application creates an app with a lifespan context manager that attempts to load model artifacts. If loading fails, it sets artifacts to `None` and logs the exception, keeping `/health` available. Endpoints check for artifacts and return appropriate HTTP status codes:

- `/health`: Returns 503 when model is unavailable.
- `/predict`: Validates features, maps errors to 422 or 500, and returns prediction.
- `/predict/batch`: Enforces upload size, decodes UTF-8, delegates to batch analyzer, and returns structured summaries.

```mermaid
flowchart TD
Start(["Request Received"]) --> CheckArtifacts{"Artifacts loaded?"}
CheckArtifacts --> |No| Return503["Return 503 Model Unavailable"]
CheckArtifacts --> |Yes| ValidateInput["Validate Input Schema"]
ValidateInput --> Valid{"Valid?"}
Valid --> |No| Return422["Return 422 Invalid Features"]
Valid --> |Yes| Predict["Call predict_class or analyse_csv"]
Predict --> Success["Return Prediction or BatchSummary"]
Predict --> Failure["Log Exception and Return 500"]
```

**Diagram sources**
- [backend/main.py:41-85](file://backend/main.py#L41-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

**Section sources**
- [backend/main.py:38-123](file://backend/main.py#L38-L123)

### Model Artifacts Loading and Validation
The model loader reads three artifacts:

- `features.json`: Ordered list of 33 feature names.
- `label_mapping.json`: Mapping from class name to integer ID.
- `frozen_pipeline.joblib`: Serialized scikit-learn pipeline with a `predict` method.

It validates uniqueness and types, ensures the pipeline has a callable `predict`, and adds the model directory to `sys.path` so pickled objects can resolve their dependencies.

```mermaid
flowchart TD
LoadStart["load_artifacts()"] --> CheckDir{"MODEL_DIR exists?"}
CheckDir --> |No| RaiseFileNotFound["Raise FileNotFoundError"]
CheckDir --> |Yes| AddPath["Add model dir to sys.path"]
AddPath --> ReadFeatures["Read features.json"]
ReadFeatures --> ValidateFeatures{"Unique non-empty strings?"}
ValidateFeatures --> |No| RaiseValueError["Raise ValueError"]
ValidateFeatures --> ReadLabels["Read label_mapping.json"]
ReadLabels --> ValidateLabels{"Dict of string→int?"}
ValidateLabels --> |No| RaiseValueError
ValidateLabels --> LoadPipeline["Load frozen_pipeline.joblib"]
LoadPipeline --> HasPredict{"Has callable predict?"}
HasPredict --> |No| RaiseTypeError["Raise TypeError"]
HasPredict --> ReturnArtifacts["Return ModelArtifacts"]
```

**Diagram sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

**Section sources**
- [backend/model.py:13-70](file://backend/model.py#L13-L70)
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [models/rf_baseline_seed7/20261015_151127/label_mapping.json:1-8](file://models/rf_baseline_seed7/20261015_151127/label_mapping.json#L1-L8)

### Single-Row Prediction Contract
Single-row prediction enforces:

- All 33 features must be present.
- Values must be JSON scalars: string, number, boolean, or null.
- Floats must be finite.
- Unknown extra fields are ignored by the saved preprocessing.
- The pipeline returns one integer class ID, which is mapped back to a class name.

```mermaid
flowchart TD
Entry(["predict_class(features)"]) --> MissingCheck["Check missing features"]
MissingCheck --> Missing{"Missing?"}
Missing --> |Yes| RaiseInvalid["Raise InvalidFeaturesError"]
Missing --> TypeCheck["Validate value types and finiteness"]
TypeCheck --> BuildRow["Build ordered row from artifacts.features"]
BuildRow --> Predict["pipeline.predict(DataFrame([row]))"]
Predict --> ValidatePrediction{"One int class_id?"}
ValidatePrediction --> |No| RaiseRuntime["Raise RuntimeError"]
ValidatePrediction --> MapName["Map class_id to class_name"]
MapName --> Return(["Return (class_name, class_id)"])
```

**Diagram sources**
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

### Batch Classification Flow
Batch classification reads CSV text, strips BOM, validates headers, identifies an optional label column, and processes rows in chunks. It prefers bulk prediction but falls back to row-by-row prediction when a chunk fails, preserving per-row rejection reasons.

```mermaid
flowchart TD
Start(["analyse_csv(text, artifacts)"]) --> StripBOM["Strip leading BOM"]
StripBOM --> EmptyCheck{"Empty content?"}
EmptyCheck --> |Yes| RaiseInvalidCsv["Raise InvalidCsvError"]
EmptyCheck --> ReadHeader["Read header with pandas"]
ReadHeader --> CheckColumns{"All 33 features present?"}
CheckColumns --> |No| RaiseInvalidCsv
CheckColumns --> IdentifyLabel["Identify unambiguous label column"]
IdentifyLabel --> IterateChunks["Iterate CSV chunks"]
IterateChunks --> BulkPredict["Try bulk pipeline.predict"]
BulkPredict --> BulkOK{"Bulk succeeded?"}
BulkOK --> |Yes| RecordOutcome["Record classified outcome"]
BulkOK --> |No| RowFallback["Retry row-by-row"]
RowFallback --> RecordRejected["Record rejection reason"]
RecordOutcome --> NextChunk["Next chunk"]
RecordRejected --> NextChunk
NextChunk --> Summarize["Compute totals, timing, counts"]
Summarize --> ReturnSummary["Return BatchSummary"]
```

**Diagram sources**
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)

**Section sources**
- [backend/batch.py:21-27](file://backend/batch.py#L21-L27)
- [backend/batch.py:71-165](file://backend/batch.py#L71-L165)
- [backend/batch.py:168-206](file://backend/batch.py#L168-L206)

### Feature Extraction Engine
The feature extractor validates TShark availability, builds a command extracting exactly 33 fields, executes TShark, parses tabular output into a DataFrame, validates column count and order, and writes CSV. It captures version information, execution time, warnings, and errors.

```mermaid
flowchart TD
Init(["FeatureExtractor.__init__"]) --> LoadFeatures["Load features.json or defaults"]
LoadFeatures --> VerifyTShark["verify_tshark_installed()"]
VerifyTShark --> Extract["extract_from_pcap(pcap_path, output_csv_path)"]
Extract --> ValidateInput{"PCAP exists and valid extension?"}
ValidateInput --> |No| RaiseError["Raise FileNotFoundError or warning"]
ValidateInput --> BuildCmd["_build_tshark_command()"]
BuildCmd --> RunTShark["subprocess.run(cmd)"]
RunTShark --> ParseOutput["_parse_tshark_output()"]
ParseOutput --> ValidateCols["_validate_columns()"]
ValidateCols --> WriteCSV["df.to_csv(output_csv_path)"]
WriteCSV --> Result["Return ExtractionResult"]
```

**Diagram sources**
- [src/feature_extractor.py:79-113](file://src/feature_extractor.py#L79-L113)
- [src/feature_extractor.py:148-164](file://src/feature_extractor.py#L148-L164)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

**Section sources**
- [src/feature_extractor.py:21-31](file://src/feature_extractor.py#L21-L31)
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_extractor.py:148-164](file://src/feature_extractor.py#L148-L164)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### Dashboard Diagnostics and Payload Construction
The dashboard polls `/health` every 15 seconds, displays connection and model status, and constructs prediction payloads according to the model’s feature contract. It also handles CSV sample loading, row selection, type inference, and batch result visualization.

```mermaid
sequenceDiagram
participant UI as "App.tsx"
participant Health as "/health"
participant CSV as "csvTools.ts"
participant API as "/predict"
UI->>Health : GET /health
Health-->>UI : {status, model_loaded}
UI->>CSV : readCsvSample(file, rowIndex)
CSV-->>UI : headers, row, rowNumber
UI->>API : POST /predict {features}
API-->>UI : {prediction, class_id}
```

**Diagram sources**
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [dashboard/src/App.tsx:418-551](file://dashboard/src/App.tsx#L418-L551)
- [dashboard/src/csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)

**Section sources**
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [dashboard/src/App.tsx:418-551](file://dashboard/src/App.tsx#L418-L551)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [dashboard/src/csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [dashboard/src/modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)

## Dependency Analysis
MQTTGuard depends on:

- Python packages: FastAPI, Uvicorn, NumPy, Pandas, scikit-learn, joblib.
- External binary: TShark for PCAP parsing.
- Optional broker: Mosquitto for MQTT traffic capture.
- Model artifacts: Frozen pipeline and metadata files.

```mermaid
graph LR
FastAPI["fastapi"] --> App["backend/main.py"]
Uvicorn["uvicorn"] --> App
NumPy["numpy"] --> Model["backend/model.py"]
Pandas["pandas"] --> Batch["backend/batch.py"]
Scikit["scikit-learn"] --> Pipeline["Saved Pipeline"]
Joblib["joblib"] --> Model
TShark["tshark binary"] --> Extractor["src/feature_extractor.py"]
Mosquitto["mosquitto broker"] --> Capture["PCAP Traffic"]
Capture --> Extractor
```

**Diagram sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [src/feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [src/feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [mosquitto-test.conf:1-5](file://mosquitto-test.conf#L1-L5)

## Performance Considerations
Performance bottlenecks typically occur in two areas:

- Feature extraction: TShark subprocess execution, large PCAP parsing, and CSV writing.
- Model inference: Pandas DataFrame construction and scikit-learn pipeline prediction.

Profiling techniques:

- For feature extraction:
  - Measure `extraction_time_seconds` in `ExtractionResult`.
  - Log TShark command and stderr on failure.
  - Monitor record count and warnings about missing MQTT packets.
  - Use `decode_as` to force protocol decoding when ports differ from default.

- For model inference:
  - Use batch endpoint to measure `processing_seconds` and `records_per_second`.
  - Inspect `rejected_records` and rejection reasons to detect unseen categories.
  - Compare dashboard-reported elapsed time with backend timing.

Optimization strategies:

- Reduce PCAP size or filter to relevant flows before extraction.
- Ensure TShark is installed and accessible; avoid repeated version checks by caching.
- Prefer batch prediction for throughput; avoid excessive single-row requests.
- Keep feature values within the saved category vocabulary to prevent fallback row-by-row prediction.
- Monitor memory usage during large CSV processing; chunk size is configurable in the batch processor.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Deployment Issues

#### Model Not Loaded
Symptoms:
- `/health` returns 503 with detail indicating model is unavailable.
- Dashboard shows “Model unavailable” or “Backend offline”.

Root causes:
- Missing model directory.
- Corrupted or incompatible `frozen_pipeline.joblib`.
- Mismatched `features.json` or `label_mapping.json`.
- Pickle dependency resolution failure due to missing preprocessing module path.

Resolution steps:
1. Confirm the model directory exists at the path used by the model loader.
2. Verify `features.json` contains exactly 33 unique non-empty feature names.
3. Verify `label_mapping.json` maps class names to integer IDs.
4. Ensure the model directory is added to `sys.path` so pickled objects can resolve imports.
5. Restart the API and check logs for artifact loading exceptions.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

#### Invalid Feature Values
Symptoms:
- `/predict` returns 422 with details about missing features, unsupported types, or non-finite numbers.
- Dashboard shows validation errors for feature inputs.

Root causes:
- Missing required features.
- Non-scalar JSON values.
- Infinite or NaN floats.
- Categories not seen by the frozen encoder.

Resolution steps:
1. Ensure all 33 features are present and ordered as expected.
2. Convert NumPy scalars to Python scalars before sending JSON.
3. Replace infinite or NaN values with finite numbers.
4. Use values from the same extraction process that produced the training data.
5. For batch CSV, inspect `rejected` entries and their reasons.

**Section sources**
- [backend/model.py:81-117](file://backend/model.py#L81-L117)
- [backend/main.py:64-85](file://backend/main.py#L64-L85)
- [dashboard/src/App.tsx:480-551](file://dashboard/src/App.tsx#L480-L551)

#### Batch Upload Too Large
Symptoms:
- `/predict/batch` returns 413 with message about exceeding the batch limit.
- Dashboard shows file size validation error.

Root causes:
- Uploaded CSV exceeds 50 MB.

Resolution steps:
1. Split CSV into smaller files.
2. Adjust client-side validation to match server limits.
3. Consider streaming or chunked processing if larger batches are required.

**Section sources**
- [backend/main.py:87-106](file://backend/main.py#L87-L106)
- [dashboard/src/batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)

#### TShark Not Found or Failing
Symptoms:
- Feature extraction raises runtime errors about TShark not found or version check timeout.
- Extraction result contains errors and zero records.

Root causes:
- TShark not installed or not in PATH.
- Incorrect `tshark_path`.
- Protocol decoding mismatch.
- PCAP contains no MQTT packets.

Resolution steps:
1. Install Wireshark/TShark or provide the correct executable path.
2. Test `tshark -v` manually.
3. Use `decode_as` if MQTT runs on a non-default port.
4. Verify PCAP contains MQTT traffic.
5. Inspect `errors` and `warnings` in `ExtractionResult`.

**Section sources**
- [src/feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)

#### Dashboard Cannot Reach Backend
Symptoms:
- Dashboard shows “Backend offline”.
- Health polling fails.

Root causes:
- FastAPI server not running.
- Wrong host/port.
- Network or CORS issues.

Resolution steps:
1. Start Uvicorn serving the FastAPI app.
2. Confirm the dashboard targets `http://127.0.0.1:8000`.
3. Check browser console for network errors.
4. Verify `/health` responds directly.

**Section sources**
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)

#### Evaluation Script Failures
Symptoms:
- `evaluate_api.py` reports missing datasets, invalid records, or API errors.
- Confusion matrix includes `__api_error__`.

Root causes:
- Missing CSV dataset files.
- Feature mismatch between datasets and model.
- API unreachable or returning unexpected responses.

Resolution steps:
1. Ensure dataset files exist under the configured data directory.
2. Verify datasets contain the 33 required features.
3. Confirm the API URL is reachable.
4. Review generated `predictions.csv`, `confusion_matrix.csv`, and `evaluation_summary.json`.

**Section sources**
- [evaluate_api.py:35-103](file://evaluate_api.py#L35-L103)
- [evaluate_api.py:129-185](file://evaluate_api.py#L129-L185)
- [evaluate_api.py:241-295](file://evaluate_api.py#L241-L295)

## Maintenance Procedures

### Model Updates
Safe update procedure:

1. Prepare new artifacts:
   - New `frozen_pipeline.joblib`.
   - Updated `features.json` and `label_mapping.json`.
   - Keep the same directory layout under `models/rf_baseline_seed7/<timestamp>/`.

2. Validate artifacts:
   - Ensure 33 unique feature names.
   - Ensure label mapping contains all expected classes.
   - Ensure pipeline has a callable `predict`.

3. Back up current artifacts before replacement.

4. Restart the API and verify `/health`.

5. Run evaluation script against a small sample to confirm predictions remain stable.

6. Roll back if health or evaluation degrades.

**Section sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [evaluate_api.py:119-185](file://evaluate_api.py#L119-L185)

### Dependency Upgrades
Upgrade procedure:

1. Pin versions in `backend/requirements.txt`.
2. Create a virtual environment and install dependencies.
3. Test `/health`, `/predict`, and `/predict/batch`.
4. Re-run evaluation script.
5. Verify TShark compatibility if upgrading system binaries.
6. Document Python, NumPy, Pandas, scikit-learn, and joblib versions in run logs.

**Section sources**
- [backend/requirements.txt:1-7](file://backend/requirements.txt#L1-L7)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:61-68](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L61-L68)

### System Health Checks
Routine checks:

- API health:
  - `GET /health` should return `{status: "ok", model_loaded: true}`.
- Dashboard connectivity:
  - Confirm “Backend connected” and “Model loaded”.
- Model artifacts:
  - Verify `features.json`, `label_mapping.json`, and pipeline file exist.
- TShark:
  - Run version check and extract a small PCAP sample.
- Batch throughput:
  - Upload a known CSV and inspect `processing_seconds` and `records_per_second`.
- Evaluation:
  - Run `evaluate_api.py` and compare accuracy, macro F1, and balanced accuracy over time.

**Section sources**
- [backend/main.py:57-62](file://backend/main.py#L57-L62)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [src/feature_extractor.py:148-164](file://src/feature_extractor.py#L148-L164)
- [evaluate_api.py:277-295](file://evaluate_api.py#L277-L295)

## Backup and Recovery Strategy

### What to Back Up
- Model artifacts directory:
  - `models/rf_baseline_seed7/<timestamp>/frozen_pipeline.joblib`
  - `models/rf_baseline_seed7/<timestamp>/features.json`
  - `models/rf_baseline_seed7/<timestamp>/label_mapping.json`
  - `models/rf_baseline_seed7/<timestamp>/run_config.json`
- Configuration:
  - `mosquitto-test.conf`
  - Any custom TShark paths or decode-as mappings.
- Evaluation outputs:
  - `results/api_evaluation/*/classification_report.json`
  - `results/api_evaluation/*/evaluation_summary.json`
  - `results/api_evaluation/*/predictions.csv`
  - `results/api_evaluation/*/confusion_matrix.csv`

### Recovery Procedure
1. Restore model artifacts to the expected directory.
2. Verify artifact integrity using the model loader validation rules.
3. Restart the API.
4. Run `/health` and a small prediction test.
5. Re-run evaluation script to confirm metrics.
6. If recovery fails, revert to the previous known-good artifact timestamp.

**Section sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [models/rf_baseline_seed7/20261015_151127/run_config.json:1-86](file://models/rf_baseline_seed7/20261015_151127/run_config.json#L1-L86)
- [evaluate_api.py:241-295](file://evaluate_api.py#L241-L295)

## Capacity Planning and Scaling

### Throughput Guidelines
- Single-row prediction latency depends on model inference and network round-trip time.
- Batch throughput depends on CSV size, chunk size, and model complexity.
- Feature extraction throughput depends on PCAP size and TShark performance.

### Scaling Recommendations
- Horizontal scaling:
  - Run multiple API workers behind a reverse proxy.
  - Keep model artifacts read-only and shared across workers.
- Vertical scaling:
  - Increase CPU cores for faster TShark and scikit-learn inference.
  - Increase memory for large CSV processing.
- Storage:
  - Archive PCAP files separately from model artifacts.
  - Rotate evaluation results and batch outputs.

### Regression Detection
- Track evaluation metrics over time:
  - Accuracy.
  - Macro F1.
  - Balanced accuracy.
  - Invalid records and API errors.
- Alert on:
  - Sudden drop in accuracy or macro F1.
  - Increase in rejected records.
  - Increase in API errors.
  - Degradation in `records_per_second`.

**Section sources**
- [backend/batch.py:21-24](file://backend/batch.py#L21-L24)
- [evaluate_api.py:277-295](file://evaluate_api.py#L277-L295)

## Runbooks

### Incident Response: Model Unavailable
1. Check `/health`.
2. Inspect API logs for artifact loading exceptions.
3. Verify model directory and files.
4. Restart the API.
5. If unresolved, restore backup artifacts.
6. Validate with evaluation script.

**Section sources**
- [backend/main.py:41-49](file://backend/main.py#L41-L49)
- [backend/model.py:34-70](file://backend/model.py#L34-L70)

### Incident Response: High Rejection Rate
1. Inspect batch `rejected` entries.
2. Identify unseen categories or malformed features.
3. Compare input CSV headers with `features.json`.
4. Validate numeric types and finiteness.
5. Update feature extraction pipeline if source format changed.
6. Retrain model only after validating data provenance.

**Section sources**
- [backend/batch.py:168-196](file://backend/batch.py#L168-L196)
- [backend/model.py:81-117](file://backend/model.py#L81-L117)

### Incident Response: Slow Batch Processing
1. Measure `processing_seconds` and `records_per_second`.
2. Check CSV size and chunk size.
3. Profile TShark extraction if upstream bottleneck.
4. Monitor CPU and memory usage.
5. Scale horizontally or vertically as needed.

**Section sources**
- [backend/batch.py:147-165](file://backend/batch.py#L147-L165)
- [src/feature_extractor.py:261-271](file://src/feature_extractor.py#L261-L271)

### System Restoration After Corruption
1. Stop services.
2. Restore model artifacts and configuration backups.
3. Verify file permissions and paths.
4. Start API and dashboard.
5. Run health check and evaluation script.
6. Monitor for regression.

**Section sources**
- [backend/model.py:34-70](file://backend/model.py#L34-L70)
- [evaluate_api.py:241-295](file://evaluate_api.py#L241-L295)

## Conclusion
MQTTGuard’s operational reliability depends on strict adherence to the model feature contract, healthy model artifacts, and functional external tools like TShark. Operators should use `/health`, batch summaries, evaluation scripts, and dashboard diagnostics to detect issues early. Maintain versioned model artifacts, pin dependencies, and follow the provided runbooks for rapid incident response and restoration. Regular capacity planning and regression detection will help sustain performance as traffic patterns and model versions evolve.