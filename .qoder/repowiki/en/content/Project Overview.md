# Project Overview

<cite>
**Referenced Files in This Document**
- [backend/main.py](file://backend/main.py)
- [backend/README.md](file://backend/README.md)
- [dashboard/src/App.tsx](file://dashboard/src/App.tsx)
- [dashboard/README.md](file://dashboard/README.md)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [src/feature_validator.py](file://src/feature_validator.py)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [dashboard/src/modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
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
MQTTGuard is an MQTT traffic anomaly detection system that turns network captures into actionable security signals. It extracts a fixed set of TCP and MQTT features from PCAP files, transforms them into model-ready feature vectors, and classifies each record as one of six categories: Legitimate, Slowite, DoS, Malformed, Flood, or Bruteforce.

At a high level, the project combines four layers:
- A TShark-based feature extraction pipeline that reads PCAP/PCAPNG files and produces CSVs with 33 named features.
- A frozen Random Forest ML pipeline trained on historical MQTTset data, including preprocessing and category encoders.
- A FastAPI backend that loads model artifacts and exposes prediction endpoints for single rows and batch CSVs.
- A React dashboard that lets users inspect features, submit feature vectors, run batch analysis, and review classification results.

For beginners, think of MQTTGuard as a three-stage workflow: capture, extract, classify. You start with a PCAP file containing MQTT traffic, convert it into structured features, and then ask the saved classifier to label the traffic. For experienced developers, the key contract is the 33-feature schema, the frozen preprocessing pipeline, and the `/predict` and `/predict/batch` endpoints.

## Project Structure
The repository is organized by responsibility rather than by protocol layer:
- `src/` contains the TShark-driven feature extraction and validation tools used to produce and check feature vectors.
- `models/...` stores the training script, preprocessing definitions, and serialized model artifacts.
- `backend/` implements the FastAPI service that serves predictions without retraining or modifying model artifacts.
- `dashboard/` provides the React interface for live inference, batch uploads, and result inspection.
- `experiments/`, `results/`, and `data/` contain research scripts, evaluation outputs, and sample datasets.

```mermaid
graph TB
PCAP["PCAP / PCAPNG Capture"] --> Extractor["Feature Extraction<br/>TShark + 33 Features"]
Extractor --> FeatureCSV["Feature Vector CSV"]
FeatureCSV --> Validator["Feature Validator<br/>Schema & Category Check"]
FeatureCSV --> Backend["FastAPI Backend<br/>Prediction Endpoints"]
ModelArtifacts["Model Artifacts<br/>Frozen RF Pipeline"] --> Backend
Backend --> Dashboard["React Dashboard<br/>Inference & Batch UI"]
Dashboard --> Results["Classification Output<br/>Legitimate / Slowite / DoS / Malformed / Flood / Bruteforce"]
```

**Diagram sources**
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_validator.py:37-100](file://src/feature_validator.py#L37-L100)
- [backend/main.py:38-85](file://backend/main.py#L38-L85)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:198-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L198-L247)
- [dashboard/src/App.tsx:236-349](file://dashboard/src/App.tsx#L236-L349)

**Section sources**
- [backend/README.md:1-23](file://backend/README.md#L1-L23)
- [dashboard/README.md:1-25](file://dashboard/README.md#L1-L25)

## Core Components
MQTTGuard’s core components are tightly coupled around a shared feature contract:

| Component | Responsibility | Key Contract |
|---|---|---|
| Feature extractor | Parses PCAP/PCAPNG through TShark and writes exactly 33 feature columns. | Column names and order must match the model’s expected feature vector. |
| Feature validator | Checks schema, missing values, numeric sanity, and unseen categories against preprocessing artifacts. | Returns compatibility status and diagnostics before prediction. |
| Model artifacts | Frozen Random Forest pipeline plus preprocessing encoder and label mapping. | Accepts DataFrame-style feature vectors; returns integer class IDs mapped to class names. |
| Backend | Loads artifacts once and exposes `/health`, `/predict`, and `/predict/batch`. | JSON requests with all 33 features; responses include predicted class name and class ID. |
| Dashboard | Provides manual feature entry, CSV import, batch upload, and result visualization. | Sends feature vectors to the backend and displays classifications per row. |

The six supported classes are:
- Legitimate: expected MQTT communication with no detected anomaly.
- Slowite: slow-rate MQTT connection behavior.
- DoS: denial-of-service traffic patterns.
- Malformed: malformed or protocol-invalid MQTT traffic.
- Flood: high-volume flooding behavior.
- Bruteforce: repeated credential-guessing behavior.

**Section sources**
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-24](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L24)
- [dashboard/src/App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [dashboard/src/modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

## Architecture Overview
MQTTGuard follows a classic offline-extraction-plus-online-inference architecture. The ML model is not trained at runtime; instead, the backend loads precomputed model artifacts and applies them to feature vectors produced by the same extraction and preprocessing logic used during training.

```mermaid
sequenceDiagram
participant User as "User"
participant Dashboard as "React Dashboard"
participant Backend as "FastAPI Backend"
participant Model as "Frozen RF Pipeline"
participant Extractor as "TShark Feature Extractor"
User->>Extractor : "Run extraction on PCAP"
Extractor-->>User : "Feature vector CSV"
User->>Dashboard : "Upload CSV or enter feature vector"
Dashboard->>Backend : "POST /predict or POST /predict/batch"
Backend->>Model : "Transform features and predict"
Model-->>Backend : "Class ID"
Backend-->>Dashboard : "Prediction and class ID"
Dashboard-->>User : "Classification result"
```

**Diagram sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [backend/main.py:64-121](file://backend/main.py#L64-L121)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:244-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L247)
- [dashboard/src/App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

The system processes PCAP files through a 33-feature extraction pipeline to produce classifications by enforcing strict feature compatibility. The extracted CSV must contain the exact feature names expected by the frozen preprocessing pipeline. The backend validates model availability, converts the incoming feature payload into the format required by the saved pipeline, and returns a human-readable class name alongside its internal class ID.

**Section sources**
- [backend/main.py:38-85](file://backend/main.py#L38-L85)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [dashboard/src/App.tsx:505-550](file://dashboard/src/App.tsx#L505-L550)

## Detailed Component Analysis

### TShark-Based Feature Extraction
The feature extraction engine invokes TShark to read PCAP or PCAPNG files and output exactly 33 fields. It supports optional decode-as mappings, validates column counts and ordering, and reports warnings such as missing MQTT packets.

Key behaviors:
- Uses a default list of 33 TShark fields aligned with the model’s feature contract.
- Builds a TShark command with display filters, field selection, and CSV formatting.
- Parses TShark output into a pandas DataFrame while preserving empty strings.
- Validates column count, missing columns, extra columns, and column order.
- Writes the resulting feature vector CSV and records extraction metadata.

```mermaid
flowchart TD
Start(["Start Extraction"]) --> ValidateInput["Validate PCAP Path and Extension"]
ValidateInput --> VerifyTshark["Verify TShark Installation"]
VerifyTshark --> BuildCommand["Build TShark Command<br/>with 33 Fields"]
BuildCommand --> RunTshark["Run TShark Against PCAP"]
RunTshark --> ParseOutput["Parse Output Into DataFrame"]
ParseOutput --> ValidateColumns["Validate Columns and Order"]
ValidateColumns --> WriteCSV["Write Feature Vector CSV"]
WriteCSV --> Report["Return ExtractionResult"]
```

**Diagram sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)
- [src/feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)

**Section sources**
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-380](file://src/feature_extractor.py#L273-L380)

### Feature Validation Layer
The feature validator ensures that extracted feature vectors are compatible with the frozen preprocessing pipeline. It checks:
- Expected 33-column schema.
- Missing or extra columns.
- Completely empty rows.
- Numeric sanity ranges for selected fields.
- Unseen categorical values using saved category vocabularies.

This component is especially important when moving between different capture environments or TShark versions, because unseen categories will cause the saved encoder to reject predictions.

```mermaid
flowchart TD
Input(["Feature DataFrame"]) --> SchemaCheck["Check Expected 33 Columns"]
SchemaCheck --> ValueChecks["Check Empty Rows and Numeric Sanity"]
ValueChecks --> CategoryLoad{"Category Vocabularies Available?"}
CategoryLoad --> |No| ReportUnavailable["Report Unavailable Vocabulary"]
CategoryLoad --> |Yes| CategoryCheck["Check Unseen Categories"]
CategoryCheck --> Compatibility["Compute Compatibility Status"]
ReportUnavailable --> Compatibility
Compatibility --> Output(["ValidationReport"])
```

**Diagram sources**
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

**Section sources**
- [src/feature_validator.py:37-100](file://src/feature_validator.py#L37-L100)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)

### Frozen Random Forest Model Artifacts
The model artifacts represent a replication of the MQTTset Random Forest baseline. They include:
- A frozen category encoder that applies the saved global vocabulary without refitting.
- A RandomForestClassifier trained on the 33 features.
- Metadata such as feature names, class labels, seed, split configuration, and version information.

Important characteristics:
- The preprocessing expects a DataFrame with named features.
- Missing values are filled with zero during preprocessing.
- Unknown categories are rejected explicitly.
- No scaling or feature selection is applied at prediction time.
- The frozen pipeline serializes both the encoder and the classifier together.

```mermaid
classDiagram
class FrozenCategoryEncoder {
+categories
+fit(X, y)
+transform(X)
}
class RandomForestClassifier {
+predict(X)
+get_params()
}
class PreprocessingPipeline {
+preprocess
+rf
+predict(X)
}
FrozenCategoryEncoder --> RandomForestClassifier : "feeds encoded features"
PreprocessingPipeline --> FrozenCategoryEncoder : "uses"
PreprocessingPipeline --> RandomForestClassifier : "uses"
```

**Diagram sources**
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-24](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L24)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:198-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L198-L247)

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L79)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:119-247](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L119-L247)

### FastAPI Backend and Prediction Endpoints
The backend is intentionally minimal: it loads the saved pipeline once, exposes health and prediction routes, and protects callers from internal exceptions.

Endpoints:
- `GET /health`: Reports whether the API started with usable model artifacts.
- `POST /predict`: Classifies one feature vector.
- `POST /predict/batch`: Classifies every record of an uploaded feature CSV.

Request and response contracts:
- Single prediction request includes a `features` dictionary with all 33 named features.
- Response includes `prediction` (class name) and `class_id` (integer).
- Batch endpoint accepts raw UTF-8 CSV, enforces a size limit, and returns aggregate summaries plus per-record detail for a bounded number of rows.

Error handling:
- Missing or unavailable model artifacts return HTTP 503.
- Invalid feature shapes or unsupported category values return HTTP 422.
- Unexpected failures return HTTP 500 with safe error messages.

```mermaid
sequenceDiagram
participant Client as "Client or Dashboard"
participant FastAPI as "FastAPI App"
participant ModelLoader as "Model Artifacts"
participant Predictor as "predict_class"
Client->>FastAPI : "POST /predict"
FastAPI->>ModelLoader : "Load saved pipeline"
ModelLoader-->>FastAPI : "Artifacts or None"
FastAPI->>Predictor : "Validate features and predict"
Predictor-->>FastAPI : "Class name and class ID"
FastAPI-->>Client : "Prediction response"
```

**Diagram sources**
- [backend/main.py:38-85](file://backend/main.py#L38-L85)
- [backend/main.py:87-121](file://backend/main.py#L87-L121)

**Section sources**
- [backend/main.py:38-133](file://backend/main.py#L38-L133)
- [backend/README.md:53-126](file://backend/README.md#L53-L126)

### React Dashboard and Inference Workflow
The dashboard provides a user-friendly interface for working with feature vectors and model predictions. Its main responsibilities include:
- Checking backend health and model availability.
- Loading baseline evaluation data and API samples.
- Presenting the six traffic classes and their descriptions.
- Allowing manual entry of the 33-feature vector.
- Importing a sample row from a feature CSV.
- Submitting predictions to `/predict` and displaying results.
- Running batch analysis via `/predict/batch`.

The dashboard treats the backend as a local inference endpoint and emphasizes that predictions come from a saved Random Forest model using 33 features.

```mermaid
flowchart TD
OpenDashboard["Open Dashboard"] --> HealthCheck["Poll /health Every 15 Seconds"]
HealthCheck --> LoadData["Load Baseline and API Sample Data"]
LoadData --> Overview["Overview Panel<br/>Classes, Metrics, Status"]
Overview --> PredictionForm["Traffic Prediction Form<br/>33 Feature Fields"]
PredictionForm --> SubmitPrediction["POST /predict"]
SubmitPrediction --> ResultDisplay["Show Predicted Class and Class ID"]
Overview --> BatchAnalysis["Batch Analysis<br/>Upload Feature CSV"]
BatchAnalysis --> BatchEndpoint["POST /predict/batch"]
BatchEndpoint --> BatchResults["Class Distribution, Rejections, Results Table"]
```

**Diagram sources**
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [dashboard/src/App.tsx:236-349](file://dashboard/src/App.tsx#L236-L349)
- [dashboard/src/App.tsx:418-550](file://dashboard/src/App.tsx#L418-L550)

**Section sources**
- [dashboard/src/App.tsx:64-82](file://dashboard/src/App.tsx#L64-L82)
- [dashboard/src/App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [dashboard/src/App.tsx:236-349](file://dashboard/src/App.tsx#L236-L349)
- [dashboard/src/App.tsx:418-550](file://dashboard/src/App.tsx#L418-L550)
- [dashboard/README.md:21-25](file://dashboard/README.md#L21-L25)

### Practical Workflow Example: From PCAP to Classification
A complete end-to-end workflow looks like this:

1. **Capture**: Record MQTT traffic into a PCAP or PCAPNG file.
2. **Extract**: Run the feature extractor to produce a CSV with 33 named features.
3. **Validate**: Optionally run the feature validator to confirm schema and category compatibility.
4. **Prepare**: Use the dashboard to load a sample row from the CSV or manually fill the 33 fields.
5. **Predict**: Submit the feature vector to the backend’s `/predict` endpoint.
6. **Interpret**: Read the returned class name and class ID, then map it to Legitimate, Slowite, DoS, Malformed, Flood, or Bruteforce.

For batch scenarios:
1. Generate a feature CSV for many PCAP-derived records.
2. Upload the CSV to `/predict/batch`.
3. Review total records, classified records, rejected records, per-class distribution, and per-record details.
4. Download the results CSV for further analysis or reporting.

**Section sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [dashboard/src/App.tsx:443-550](file://dashboard/src/App.tsx#L443-L550)
- [backend/README.md:105-126](file://backend/README.md#L105-L126)

## Dependency Analysis
The project has clear separation between data preparation, model serving, and user interaction:

- The feature extractor depends on TShark and pandas.
- The feature validator depends on pandas, numpy, and optionally the saved preprocessing artifacts.
- The backend depends on FastAPI, Pydantic, and the saved model artifacts.
- The dashboard depends on the backend’s REST contract and the frontend metadata describing feature types and class IDs.
- The model artifacts depend on scikit-learn, pandas, numpy, and joblib.

```mermaid
graph LR
TShark["TShark"] --> Extractor["Feature Extractor"]
Pandas["pandas"] --> Extractor
Pandas --> Validator["Feature Validator"]
Numpy["numpy"] --> Validator
Joblib["joblib"] --> ModelArtifacts["Model Artifacts"]
Scikit["scikit-learn"] --> ModelArtifacts
FastAPI["FastAPI"] --> Backend["Prediction Backend"]
Pydantic["Pydantic"] --> Backend
React["React Dashboard"] --> Backend
Metadata["modelMetadata.ts"] --> DashboardUI["Dashboard UI"]
```

**Diagram sources**
- [src/feature_extractor.py:8-18](file://src/feature_extractor.py#L8-L18)
- [src/feature_validator.py:8-18](file://src/feature_validator.py#L8-L18)
- [backend/main.py:10-24](file://backend/main.py#L10-L24)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:17-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L31)
- [dashboard/src/modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)

**Section sources**
- [backend/main.py:10-24](file://backend/main.py#L10-L24)
- [src/feature_extractor.py:8-18](file://src/feature_extractor.py#L8-L18)
- [src/feature_validator.py:8-18](file://src/feature_validator.py#L8-L18)
- [models/rf_baseline_seed7/20261015_151127/train_rf.py:17-31](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L17-L31)
- [dashboard/src/modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)

## Performance Considerations
- Feature extraction runs TShark as a subprocess and can be I/O bound depending on PCAP size.
- Batch prediction reads CSVs in chunks and uses the same frozen pipeline, avoiding refits.
- The model training script notes that training and inference timing measures fit/predict only, excluding data preparation and disk I/O.
- The dashboard polls `/health` every 15 seconds and shows elapsed time during long batch operations.
- Large or malformed feature inputs should be validated early to avoid expensive downstream errors.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and where to look:

| Symptom | Likely Cause | Where to Investigate |
|---|---|---|
| `/health` returns 503 | Model artifacts failed to load at startup | Backend lifespan and artifact loading |
| `/predict` returns 422 | Missing, extra, or unsupported feature values | Feature validation and saved category vocabulary |
| Batch CSV rejected | Wrong columns, wrong encoding, or unseen categories | Batch endpoint and preprocessing encoder |
| TShark fails | TShark not installed, wrong path, or invalid PCAP | Feature extractor subprocess calls |
| Dashboard cannot reach backend | Backend not running or proxy misconfigured | Dashboard health polling and README instructions |

Recommended steps:
1. Confirm the backend is running and `/health` reports model loaded.
2. Verify the feature CSV has exactly 33 columns with the expected names.
3. Run the feature validator if you suspect unseen categories or missing values.
4. Compare the feature extraction process with the preprocessing assumptions: missing values filled with zero, categorical encoding without refit, and no scaling.
5. Use the dashboard’s CSV loader to inspect a specific row and validate ground truth, missing features, imputed features, and invalid features.

**Section sources**
- [backend/main.py:41-85](file://backend/main.py#L41-L85)
- [backend/README.md:42-58](file://backend/README.md#L42-L58)
- [src/feature_extractor.py:122-164](file://src/feature_extractor.py#L122-L164)
- [src/feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [dashboard/src/App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [dashboard/src/App.tsx:443-550](file://dashboard/src/App.tsx#L443-L550)

## Conclusion
MQTTGuard bridges network forensics and machine learning by turning PCAP captures into consistent 33-feature vectors and classifying them with a frozen Random Forest pipeline. The system is designed for reproducibility: the same TShark-based extraction, preprocessing assumptions, and model artifacts should be used across capture, validation, and inference.

For newcomers, the most useful mental model is: capture MQTT traffic, extract 33 features, and ask the backend to classify the resulting feature vector. For experienced users, the critical boundaries are the feature schema, the frozen preprocessing vocabulary, and the `/predict` and `/predict/batch` endpoints. When something breaks, start with health, schema, and category compatibility before assuming the model itself is at fault.

[No sources needed since this section summarizes without analyzing specific files]