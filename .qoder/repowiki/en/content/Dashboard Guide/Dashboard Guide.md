# Dashboard Guide

<cite>
**Referenced Files in This Document**   
- [App.tsx](file://dashboard/src/App.tsx)
- [main.tsx](file://dashboard/src/main.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [csvTools.ts](file://dashboard/src/csvTools.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [package.json](file://dashboard/package.json)
- [README.md](file://dashboard/README.md)
- [baseline.json](file://dashboard/public/data/baseline.json)
- [api-sample.json](file://dashboard/public/data/api-sample.json)
- [main.py](file://backend/main.py)
- [model.py](file://backend/model.py)
- [batch.py](file://backend/batch.py)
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
This guide documents the MQTTGuard React dashboard user interface. It explains how to navigate the multi-section dashboard, load sample data, submit feature values for prediction, interpret classification results, and use batch analysis tools. It also covers the health monitoring components that poll the backend service, form-based input mechanisms, visualization outputs, model metadata interpretation, responsive design considerations, and browser compatibility requirements.

The dashboard is a research prototype for inspecting MQTT traffic features and classifying network behavior using a saved Random Forest pipeline exposed by a FastAPI backend. It does not capture live packets; it consumes pre-extracted feature vectors.

## Project Structure
The dashboard is a Vite + React application. The entry point mounts the root component and imports global styles. The main application component implements navigation, health polling, overview panels, prediction forms, batch analysis, performance evaluation views, attack category descriptions, and an about page.

```mermaid
graph TB
Entry["React entry<br/>main.tsx"] --> App["Dashboard shell<br/>App.tsx"]
App --> Metadata["Model metadata<br/>modelMetadata.ts"]
App --> CsvTools["CSV row importer<br/>csvTools.ts"]
App --> BatchTools["Batch helpers<br/>batchTools.ts"]
App --> Backend["FastAPI backend<br/>main.py"]
Backend --> ModelLoader["Saved model loader<br/>model.py"]
Backend --> BatchProcessor["Batch CSV processor<br/>batch.py"]
```

**Diagram sources**
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [App.tsx:1-256](file://dashboard/src/App.tsx#L1-L256)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [main.py:1-133](file://backend/main.py#L1-L133)
- [model.py:1-118](file://backend/model.py#L1-L118)
- [batch.py:1-206](file://backend/batch.py#L1-L206)

**Section sources**
- [main.tsx:1-11](file://dashboard/src/main.tsx#L1-L11)
- [package.json:1-28](file://dashboard/package.json#L1-L28)
- [README.md:1-51](file://dashboard/README.md#L1-L51)

## Core Components
The dashboard is organized into six primary sections:

| Section | Purpose | Key UI Elements | Backend Interaction |
|---|---|---|---|
| Overview | System snapshot, class scope, baseline metrics, live API status | Status cards, class list, baseline summary, navigation buttons | Polls `/health`; loads `/data/baseline.json` and `/data/api-sample.json` |
| Traffic prediction | Submit one feature vector and view classification | Feature form grouped by TCP/MQTT prefixes, CSV row loader, result panel | `POST /predict` with JSON feature payload |
| Batch analysis | Upload a full feature CSV and review per-record results | File upload, progress timer, distribution charts, results table, rejection table | `POST /predict/batch` with raw CSV body |
| Model performance | Inspect saved evaluation artifacts | Tabs, metric cards, per-class table, confusion matrix | Loads static evaluation JSON files |
| Attack categories | Explain the six supported labels | Category cards with tone-coded symbols | No backend call |
| About & limitations | Context, caveats, and research constraints | Limitation cards and project notes | No backend call |

**Section sources**
- [App.tsx:64-80](file://dashboard/src/App.tsx#L64-L80)
- [App.tsx:96-256](file://dashboard/src/App.tsx#L96-L256)
- [App.tsx:258-389](file://dashboard/src/App.tsx#L258-L389)
- [App.tsx:418-711](file://dashboard/src/App.tsx#L418-L711)
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [App.tsx:1042-1168](file://dashboard/src/App.tsx#L1042-L1168)
- [App.tsx:1186-1232](file://dashboard/src/App.tsx#L1186-L1232)

## Architecture Overview
The dashboard communicates with a local FastAPI service. During development, the Vite server proxies `/health`, `/predict`, and `/predict/batch` to `http://127.0.0.1:8000`.

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant Vite as "Vite dev server"
participant Dashboard as "React dashboard"
participant Api as "FastAPI /health"
participant Predictor as "FastAPI /predict"
participant BatchApi as "FastAPI /predict/batch"
participant Artifacts as "Saved model artifacts"
Dashboard->>Vite : GET /health
Vite->>Api : GET /health
Api-->>Vite : {status, model_loaded}
Vite-->>Dashboard : Health response
Dashboard->>Vite : POST /predict (JSON features)
Vite->>Predictor : POST /predict
Predictor->>Artifacts : predict_class(features)
Artifacts-->>Predictor : (class_name, class_id)
Predictor-->>Dashboard : {prediction, class_id}
Dashboard->>Vite : POST /predict/batch (raw CSV)
Vite->>BatchApi : POST /predict/batch
BatchApi->>Artifacts : analyse_csv(text, artifacts)
Artifacts-->>BatchApi : BatchSummary
BatchApi-->>Dashboard : BatchSummary
```

**Diagram sources**
- [README.md:19-24](file://dashboard/README.md#L19-L24)
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)
- [main.py:57-121](file://backend/main.py#L57-L121)
- [model.py:81-118](file://backend/model.py#L81-L118)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

## Detailed Component Analysis

### Navigation and Shell
The dashboard renders a sidebar with six navigation items: Overview, Traffic prediction, Batch analysis, Model performance, Attack categories, and About & limitations. The active section controls which page component is rendered. A connection pill and sidebar health indicator show whether the backend is reachable and whether the model is loaded.

Key behaviors:
- Navigation state is stored in component state.
- The top bar shows breadcrumbs and environment context.
- Footer text clarifies that predictions are exploratory.

```mermaid
flowchart TD
Start(["App mount"]) --> LoadHealth["Poll /health every 15 seconds"]
LoadHealth --> LoadData["Load baseline.json and api-sample.json"]
LoadData --> RenderNav["Render sidebar navigation"]
RenderNav --> ActiveSection{"Which section?"}
ActiveSection --> |Overview| ShowOverview["System snapshot and class scope"]
ActiveSection --> |Prediction| ShowPrediction["Feature form and result panel"]
ActiveSection --> |Batch| ShowBatch["CSV upload and batch results"]
ActiveSection --> |Performance| ShowPerformance["Evaluation tabs and confusion matrix"]
ActiveSection --> |Categories| ShowCategories["Six-class taxonomy"]
ActiveSection --> |About| ShowAbout["Limitations and research notes"]
```

**Diagram sources**
- [App.tsx:64-71](file://dashboard/src/App.tsx#L64-L71)
- [App.tsx:96-105](file://dashboard/src/App.tsx#L96-L105)
- [App.tsx:175-256](file://dashboard/src/App.tsx#L175-L256)

**Section sources**
- [App.tsx:64-80](file://dashboard/src/App.tsx#L64-L80)
- [App.tsx:175-256](file://dashboard/src/App.tsx#L175-L256)

### Health Monitoring
The dashboard polls `/health` immediately on mount and then every 15 seconds. A successful response sets the connection state to connected and reflects whether the model is loaded. Errors set the connection to disconnected and display an error message.

Important details:
- The health check uses cache-busting so the UI reflects current backend state.
- Cleanup clears the interval when the component unmounts.
- The overview and sidebar both reflect the same health state.

```mermaid
flowchart TD
Mount["Component mounted"] --> Fetch["Fetch /health"]
Fetch --> Ok{"Response OK?"}
Ok --> |Yes| SetConnected["Set connected = true<br/>Set modelLoaded from response"]
Ok --> |No| SetError["Set connected = false<br/>Store error message"]
SetConnected --> Schedule["Schedule next check in 15 seconds"]
SetError --> Schedule
Schedule --> Unmount{"Component still mounted?"}
Unmount --> |Yes| Fetch
Unmount --> |No| Clear["Clear interval"]
```

**Diagram sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [main.py:57-62](file://backend/main.py#L57-L62)

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:210-218](file://dashboard/src/App.tsx#L210-L218)
- [App.tsx:320-348](file://dashboard/src/App.tsx#L320-L348)
- [main.py:57-62](file://backend/main.py#L57-L62)

### Overview Page
The overview page provides:
- A hero area with quick actions to run a prediction or view model metrics.
- Live API status indicators.
- Status cards for backend connection, model availability, input features, and traffic classes.
- A list of supported traffic classes.
- A baseline snapshot showing accuracy, macro F1, balanced accuracy, and a note about the held-out test split.
- An optional strip describing the separate API sample.

Interpretation guidance:
- “Backend connection” indicates whether the dashboard can reach the FastAPI service.
- “Model availability” indicates whether the saved Random Forest pipeline was loaded successfully.
- Baseline metrics describe the original held-out evaluation, not the live API sample.

**Section sources**
- [App.tsx:258-389](file://dashboard/src/App.tsx#L258-L389)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)

### Prediction Interface
The prediction interface lets users:
- Manually enter all 33 required model features.
- Load a single CSV row into the form.
- Submit the feature vector to `/predict`.
- View the predicted class, class ID, dataset label, and a disclaimer that no confidence score is provided.

Form mechanics:
- Features are grouped under TCP and MQTT headings.
- Low-cardinality features may render as dropdowns based on saved categories.
- Mixed-type features allow choosing between numeric and string inputs.
- Validation checks missing fields, numeric finiteness, integer constraints, and known category membership.
- The CSV loader reads only through the requested row and reports missing, imputed, and invalid features.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction form"
participant Csv as "CSV row importer"
participant Api as "FastAPI /predict"
participant Model as "Saved model"
User->>Csv : Select CSV file and row number
Csv-->>Form : Mapped feature values and metadata
User->>Form : Edit feature values
User->>Form : Submit
Form->>Form : Validate all 33 features
Form->>Api : POST /predict with JSON features
Api->>Model : predict_class(features)
Model-->>Api : (class_name, class_id)
Api-->>Form : {prediction, class_id}
Form-->>User : Classification result panel
```

**Diagram sources**
- [App.tsx:418-711](file://dashboard/src/App.tsx#L418-L711)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [main.py:64-85](file://backend/main.py#L64-L85)
- [model.py:81-118](file://backend/model.py#L81-L118)

**Section sources**
- [App.tsx:418-711](file://dashboard/src/App.tsx#L418-L711)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [main.py:64-85](file://backend/main.py#L64-L85)

### Batch Analysis Tools
The batch analysis tool uploads a complete feature CSV and displays:
- Selected file name and size.
- Validation status.
- Processing progress and elapsed time.
- Dataset label column detection.
- Total records, classified records, rejected records, legitimate count, suspicious count, processing time, and throughput.
- Distribution charts for all six classes and for attack categories only.
- A per-record results table capped at 200 rows.
- A rejection table listing rows refused by the saved preprocessing.
- A downloadable results CSV.

Input rules:
- Only `.csv` files are accepted.
- Empty files and files larger than 50 MB are rejected by the frontend helper.
- The backend enforces UTF-8 encoding and a 50 MB upload limit.
- All 33 model feature columns must be present.

```mermaid
flowchart TD
Choose["Choose CSV file"] --> Validate["Frontend validate file"]
Validate --> Valid{"File valid?"}
Valid --> |No| ShowError["Show validation error"]
Valid --> |Yes| Upload["POST /predict/batch with raw CSV"]
Upload --> BackendOk{"Backend response OK?"}
BackendOk --> |No| RequestError["Show request or validation error"]
BackendOk --> |Yes| Parse["Parse BatchSummary"]
Parse --> Metrics["Show totals and rates"]
Metrics --> Charts["Show class and attack distributions"]
Charts --> Table["Show first 200 records"]
Table --> Rejections["Show rejected rows"]
Rejections --> Download["Download results CSV"]
```

**Diagram sources**
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)
- [batchTools.ts:105-120](file://dashboard/src/batchTools.ts#L105-L120)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

**Section sources**
- [App.tsx:781-1002](file://dashboard/src/App.tsx#L781-L1002)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [main.py:87-121](file://backend/main.py#L87-L121)
- [batch.py:71-165](file://backend/batch.py#L71-L165)

### Performance Evaluation Views
The performance page compares two saved evaluation datasets:
- Original held-out baseline with approximately 3.62 million test rows.
- Separate API attack-only sample with 1,000 rows.

It displays:
- Evaluation scope and source path.
- Accuracy, macro F1, and balanced accuracy.
- Per-class precision, recall, F1, and support.
- A confusion matrix with intensity shading.
- Sample-specific outcome counts and warnings.

Interpretation guidance:
- The baseline is the more complete evaluation.
- The API sample contains only attack rows and should not be treated as a full six-class evaluation.
- Zero-support classes in the sample do not indicate measured performance.

**Section sources**
- [App.tsx:1042-1168](file://dashboard/src/App.tsx#L1042-L1168)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)

### Attack Categories
The attack categories page describes the six supported labels:
- Legitimate
- Slowite
- DoS
- Malformed
- Flood
- Bruteforce

Each card includes a human-readable description, a color-coded tone, and the exact model output label. The page emphasizes that a prediction is a classification from supplied features, not a severity score or automated incident verdict.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1205](file://dashboard/src/App.tsx#L1186-L1205)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

### About and Limitations
The about page explains:
- The dashboard sends feature vectors to the backend; it does not capture live traffic.
- Class imbalance can make overall accuracy look high while minority attacks have lower recall and F1.
- False negatives are possible.
- Inputs must match the expected feature extraction process.
- Evaluation scopes differ between baseline and API sample.
- The system is a research prototype and should not replace production security controls.

**Section sources**
- [App.tsx:1207-1232](file://dashboard/src/App.tsx#L1207-L1232)

## Dependency Analysis
The dashboard depends on three core modules:

| Module | Responsibility | Consumed By |
|---|---|---|
| `modelMetadata.ts` | Defines feature schema, class IDs, and example values | `App.tsx` |
| `csvTools.ts` | Streams and parses CSV rows, maps headers to model features | `App.tsx` |
| `batchTools.ts` | Validates files, formats numbers, builds distributions and result CSV | `App.tsx` |

```mermaid
graph LR
App["App.tsx"] --> Meta["modelMetadata.ts"]
App --> Csv["csvTools.ts"]
App --> Batch["batchTools.ts"]
Meta --> Types["JsonScalar, ModelFeature, classIds"]
Csv --> Meta
Batch --> Meta
```

**Diagram sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-19](file://dashboard/src/csvTools.ts#L1-L19)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

**Section sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-19](file://dashboard/src/csvTools.ts#L1-L19)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)

## Performance Considerations
- Health polling runs every 15 seconds. If the backend is slow or unavailable, this creates frequent requests. Consider increasing the interval if the backend is intentionally throttled.
- CSV row loading streams through the browser’s `ReadableStream` and stops reading once the requested row is found, avoiding full-file parsing.
- Batch analysis processes the uploaded CSV in chunks of 2,000 rows on the backend. Large files may take noticeable time; the UI shows elapsed time but does not implement streaming progress from the backend.
- The results table is capped at 200 rows for readability. Use the downloadable results CSV for full inspection.
- The frontend file size validation rejects files over 50 MB, matching the backend limit.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Backend Connection Issues
Symptoms:
- Sidebar shows “API disconnected.”
- Top bar shows “Backend offline.”
- Overview status cards show offline or unknown states.

Likely causes:
- FastAPI is not running.
- The Vite dev server is not proxying to `http://127.0.0.1:8000`.
- The model artifacts failed to load, causing `/health` to return 503.

Actions:
- Start the FastAPI service as documented.
- Confirm the Vite development URL is open.
- Check the backend logs for model artifact loading errors.

**Section sources**
- [App.tsx:107-141](file://dashboard/src/App.tsx#L107-L141)
- [App.tsx:210-232](file://dashboard/src/App.tsx#L210-L232)
- [main.py:41-62](file://backend/main.py#L41-L62)
- [README.md:5-19](file://dashboard/README.md#L5-L19)

### Prediction Validation Errors
Symptoms:
- Error banner appears before submission.
- Submission fails with an unreadable response or unsupported feature value.

Likely causes:
- One or more of the 33 features are missing.
- A numeric field is not finite or violates integer constraints.
- A low-cardinality feature does not match a saved category.
- The backend returned a non-JSON response or unexpected shape.

Actions:
- Fill all required features.
- For mixed-type features, choose the correct value type.
- Use the CSV row loader to populate validated values.
- Verify the backend `/predict` endpoint returns `{prediction, class_id}`.

**Section sources**
- [App.tsx:480-551](file://dashboard/src/App.tsx#L480-L551)
- [model.py:81-95](file://backend/model.py#L81-L95)
- [main.py:64-85](file://backend/main.py#L64-L85)

### CSV Row Import Problems
Symptoms:
- “Enter a row number of 1 or greater.”
- “Selected row has N values; expected M columns.”
- “CSV is missing required model features.”
- “CSV must be valid UTF-8 text.”

Likely causes:
- Invalid row index.
- Row length mismatch.
- Missing model feature columns.
- Non-UTF-8 content.

Actions:
- Ensure the CSV header contains all 33 model feature names.
- Use a 1-based row number.
- Confirm the file is UTF-8 text.
- Review missing, imputed, and invalid feature messages shown after loading.

**Section sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)

### Batch Upload Failures
Symptoms:
- Frontend validation error for empty, wrong extension, or oversized file.
- Backend error indicating large upload, non-UTF-8 file, or missing features.
- Records marked as rejected with encoder reasons.

Likely causes:
- File exceeds 50 MB.
- File is not UTF-8.
- Required model feature columns are missing.
- Some rows contain unseen categories or incompatible values.

Actions:
- Reduce file size or split the dataset.
- Convert the file to UTF-8.
- Add all required model feature columns.
- Inspect the rejection table for encoder-reported reasons.

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [main.py:98-118](file://backend/main.py#L98-L118)
- [batch.py:85-93](file://backend/batch.py#L85-L93)
- [batch.py:168-196](file://backend/batch.py#L168-L196)
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)

### Evaluation Data Not Loading
Symptoms:
- Overview or performance page shows a loading message or data error.
- Saved evaluation data is missing.

Likely causes:
- `/data/baseline.json` or `/data/api-sample.json` cannot be fetched.
- The files are malformed or missing required fields.

Actions:
- Confirm the static data files exist under `dashboard/public/data`.
- Validate JSON structure against the expected evaluation schema.
- Check browser network tab for 404 or parse errors.

**Section sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)

## Conclusion
The MQTTGuard dashboard provides a structured interface for inspecting MQTT traffic features, submitting predictions, and analyzing batches of feature data. Its health monitoring gives immediate feedback about backend connectivity and model availability. The prediction form enforces the model’s feature contract, while the batch tool offers detailed per-record outcomes and rejection diagnostics. Users should interpret predictions as exploratory model outputs, rely on the saved baseline for the most complete evaluation, and treat the system as a research prototype rather than a standalone security control.

[No sources needed since this section summarizes without analyzing specific files]

## Appendices

### Running the Dashboard
Start the FastAPI backend, install dashboard dependencies, and run the Vite development server. Open the printed URL and verify that the dashboard proxies API calls to the local backend.

**Section sources**
- [README.md:5-19](file://dashboard/README.md#L5-L19)
- [package.json:6-13](file://dashboard/package.json#L6-L13)

### Model Metadata Reference
The dashboard defines 33 model features. Each feature specifies its input kind, numeric kind where applicable, category count, examples, and sometimes known values. Many features default to a missing fill value of zero, which is reported to users when blank CSV cells are mapped during row import.

**Section sources**
- [modelMetadata.ts:13-21](file://dashboard/src/modelMetadata.ts#L13-L21)
- [modelMetadata.ts:25-63](file://dashboard/src/modelMetadata.ts#L25-L63)
- [csvTools.ts:166-189](file://dashboard/src/csvTools.ts#L166-L189)