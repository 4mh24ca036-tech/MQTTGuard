# Model Performance Viewer

<cite>
**Referenced Files in This Document**   
- [App.tsx](file://dashboard/src/App.tsx)
- [baseline.json](file://dashboard/public/data/baseline.json)
- [api-sample.json](file://dashboard/public/data/api-sample.json)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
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
The Model Performance Viewer is the dashboard section that presents saved evaluation artifacts for an MQTT traffic classification model. It displays two distinct evaluation datasets:

- **Baseline evaluation**: a large held-out test split used to evaluate the original Random Forest classifier.
- **API sample evaluation**: a smaller, attack-only sample evaluated through the live prediction API.

The viewer shows overall metrics, per-class precision, recall, F1 scores, support counts, and a confusion matrix across six traffic classes. It also explains how offline baseline evaluation differs from online inference results, helping users interpret model limitations and performance characteristics without confusing the two evaluation scopes.

## Project Structure
The performance viewer is implemented as part of the React dashboard. The relevant files are:

| File | Responsibility |
|---|---|
| `dashboard/src/App.tsx` | Main application shell, navigation, data loading, and the `Performance` component that renders the model performance viewer. |
| `dashboard/public/data/baseline.json` | Saved baseline evaluation metrics, per-class metrics, and confusion matrix for the original held-out test split. |
| `dashboard/public/data/api-sample.json` | Saved API sample evaluation metrics, including sampling outcomes and a separate confusion matrix. |
| `dashboard/src/modelMetadata.ts` | Model feature schema, class ID mapping, and metadata used by the dashboard. |
| `dashboard/src/batchTools.ts` | Shared formatting helpers and distribution utilities used across dashboard sections. |

```mermaid
graph TB
App["App.tsx<br/>Dashboard shell and Performance component"] --> Baseline["baseline.json<br/>Held-out baseline evaluation"]
App --> ApiSample["api-sample.json<br/>API attack-only sample evaluation"]
App --> Metadata["modelMetadata.ts<br/>Class IDs and feature schema"]
App --> Tools["batchTools.ts<br/>Formatting and distribution helpers"]
```

**Diagram sources**
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:70-72](file://dashboard/src/batchTools.ts#L70-L72)

**Section sources**
- [App.tsx:96-171](file://dashboard/src/App.tsx#L96-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:70-72](file://dashboard/src/batchTools.ts#L70-L72)

## Core Components
The performance viewer is centered around the `Performance` component. Its responsibilities include:

- Loading saved baseline and API sample evaluation data.
- Switching between the baseline and API sample views.
- Rendering overall accuracy, macro F1, and balanced accuracy.
- Rendering per-class precision, recall, F1, and support.
- Rendering a confusion matrix with color intensity proportional to cell counts.
- Showing evaluation scope context and warnings when appropriate.

```mermaid
flowchart TD
Start(["User opens Model performance"]) --> LoadData["Load baseline.json and api-sample.json"]
LoadData --> RenderScope["Render evaluation scope banner"]
RenderScope --> TabChoice{"Which dataset?"}
TabChoice --> |Baseline| ShowBaseline["Show held-out baseline metrics"]
TabChoice --> |API Sample| ShowSample["Show API sample metrics and warning"]
ShowBaseline --> PerClass["Render per-class precision, recall, F1, support"]
ShowSample --> PerClass
PerClass --> Confusion["Render confusion matrix"]
Confusion --> End(["Viewer complete"])
```

**Diagram sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)

**Section sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)

## Architecture Overview
The performance viewer follows a simple data-driven architecture:

1. On mount, the dashboard fetches `/data/baseline.json` and `/data/api-sample.json`.
2. The loaded objects are stored in React state as `baseline` and `apiSample`.
3. The `Performance` component selects one dataset based on the active tab.
4. Metrics and confusion matrix data are rendered directly from the selected evaluation object.
5. Formatting helpers from `batchTools.ts` are used for numbers and percentages.
6. Class labels are mapped using the shared category list and class ID mapping.

```mermaid
sequenceDiagram
participant Browser as "Browser"
participant Dashboard as "App.tsx"
participant Baseline as "baseline.json"
participant ApiSample as "api-sample.json"
participant User as "User"
Browser->>Dashboard : Load dashboard
Dashboard->>Baseline : GET /data/baseline.json
Dashboard->>ApiSample : GET /data/api-sample.json
Baseline-->>Dashboard : Evaluation object
ApiSample-->>Dashboard : Evaluation object
User->>Dashboard : Open Model performance
Dashboard->>Dashboard : Select baseline or API sample
Dashboard-->>User : Metrics, per-class table, confusion matrix
```

**Diagram sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)

## Detailed Component Analysis

### Data Model for Evaluation Results
Both baseline and API sample evaluations share a common structure. The dashboard defines TypeScript types for these structures:

| Field | Meaning |
|---|---|
| `source` | Artifact source path identifying where the evaluation came from. |
| `evaluation` | Human-readable description of the evaluation scope. |
| `accuracy` | Overall classification accuracy. |
| `macro_f1` | Unweighted mean F1 score across classes. |
| `balanced_accuracy` | Mean recall across supported classes. |
| `classes` | Array of per-class metrics. |
| `confusion_matrix.labels` | Ordered list of classification labels. |
| `confusion_matrix.rows` | Matrix rows representing actual classes. |

For the API sample, additional fields describe sampling outcomes:

| Field | Meaning |
|---|---|
| `sampled_rows` | Number of rows included in the API sample evaluation. |
| `successful_predictions` | Number of rows that produced a valid API response. |
| `invalid_records` | Number of records rejected during evaluation. |
| `api_errors` | Number of backend API errors. |
| `warning` | Guidance explaining why this sample should not be treated as a full evaluation. |

```mermaid
classDiagram
class ClassMetric {
+string name
+number precision
+number recall
+number f1
+number support
}
class Evaluation {
+string source
+string evaluation
+number accuracy
+number macro_f1
+number balanced_accuracy
+ClassMetric[] classes
+object confusion_matrix
}
class ApiSample {
+number sampled_rows
+number successful_predictions
+number invalid_records
+number api_errors
+string warning
}
ApiSample --|> Evaluation : "extends"
Evaluation --> ClassMetric : "contains"
```

**Diagram sources**
- [App.tsx:20-44](file://dashboard/src/App.tsx#L20-L44)

**Section sources**
- [App.tsx:20-44](file://dashboard/src/App.tsx#L20-L44)

### Baseline Evaluation Data
The baseline evaluation represents the original saved held-out test split. Key characteristics:

- Source path points to the saved Random Forest baseline run.
- Accuracy is approximately 0.9968.
- Macro F1 is approximately 0.7764.
- Balanced accuracy is approximately 0.7118.
- Six classes are present: bruteforce, dos, flood, legitimate, malformed, slowite.
- Support counts show strong class imbalance, with legitimate traffic dominating.
- The confusion matrix has six labels and six corresponding rows.

```mermaid
flowchart TD
BaselineFile["baseline.json"] --> Scope["Evaluation scope:<br/>Original saved 70/30 held-out test evaluation"]
BaselineFile --> Metrics["Overall metrics:<br/>accuracy, macro_f1, balanced_accuracy"]
BaselineFile --> Classes["Per-class metrics:<br/>precision, recall, f1, support"]
BaselineFile --> Matrix["Confusion matrix:<br/>labels and rows"]
```

**Diagram sources**
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)

**Section sources**
- [baseline.json:1-27](file://dashboard/public/data/baseline.json#L1-L27)

### API Sample Evaluation Data
The API sample evaluation is intentionally different from the baseline:

- Source path points to a separate API evaluation run.
- It evaluates 1,000 attack-only rows.
- All 1,000 rows produced successful predictions.
- There are no legitimate-class rows in this sample.
- Accuracy is approximately 0.669.
- Macro F1 is approximately 0.622.
- Balanced accuracy is approximately 0.669.
- The legitimate class has zero support and therefore zero precision, recall, and F1.
- The confusion matrix includes all six labels but the legitimate row contains only zeros.

```mermaid
flowchart TD
ApiSampleFile["api-sample.json"] --> Scope["Evaluation scope:<br/>Separate 1,000-row attack-only API sample"]
ApiSampleFile --> Outcomes["Sampling outcomes:<br/>sampled_rows, successful_predictions,<br/>invalid_records, api_errors"]
ApiSampleFile --> Warning["Warning:<br/>Not comparable to held-out baseline"]
ApiSampleFile --> Metrics["Overall metrics:<br/>accuracy, macro_f1, balanced_accuracy"]
ApiSampleFile --> Classes["Per-class metrics:<br/>legitimate has zero support"]
ApiSampleFile --> Matrix["Confusion matrix:<br/>legitimate row is empty"]
```

**Diagram sources**
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)

**Section sources**
- [api-sample.json:1-32](file://dashboard/public/data/api-sample.json#L1-L32)

### Visualization of Held-Out Test Split Results
The performance viewer visualizes three primary aggregate metrics:

| Metric | Interpretation |
|---|---|
| Accuracy | Fraction of correctly classified records out of all records in the selected evaluation set. |
| Macro F1 | Average F1 score across classes without weighting by support; useful for understanding minority-class performance. |
| Balanced accuracy | Mean recall across supported classes; helps reveal performance when classes are imbalanced. |

In the baseline view, these metrics summarize the full held-out test split. In the API sample view, they summarize only the 1,000 attack rows and must not be interpreted as a complete six-class evaluation.

**Section sources**
- [App.tsx:1098-1102](file://dashboard/src/App.tsx#L1098-L1102)
- [baseline.json:3-6](file://dashboard/public/data/baseline.json#L3-L6)
- [api-sample.json:9-11](file://dashboard/public/data/api-sample.json#L9-L11)

### Confusion Matrix Display
The confusion matrix is rendered as a table where:

- Rows represent actual classes.
- Columns represent predicted classes.
- Each cell contains the count of records falling into that actual-predicted pair.
- Cell background intensity increases with higher counts.
- Zero cells have no background fill.
- Labels are displayed using human-friendly names rather than raw keys.

For the baseline, the matrix covers all six classes and reflects the full held-out test distribution. For the API sample, the matrix still lists all six labels, but the legitimate row is empty because no legitimate samples were included.

```mermaid
flowchart TD
MatrixData["Confusion matrix data<br/>labels and rows"] --> RowHeaders["Row headers:<br/>Actual class"]
MatrixData --> ColumnHeaders["Column headers:<br/>Predicted class"]
MatrixData --> Cells["Cells:<br/>Record counts"]
Cells --> Intensity["Intensity scaling:<br/>higher count → darker green"]
RowHeaders --> Table["Confusion table"]
ColumnHeaders --> Table
Intensity --> Table
```

**Diagram sources**
- [App.tsx:1138-1162](file://dashboard/src/App.tsx#L1138-L1162)
- [baseline.json:15-25](file://dashboard/public/data/baseline.json#L15-L25)
- [api-sample.json:20-30](file://dashboard/public/data/api-sample.json#L20-L30)

**Section sources**
- [App.tsx:1138-1162](file://dashboard/src/App.tsx#L1138-L1162)
- [baseline.json:15-25](file://dashboard/public/data/baseline.json#L15-L25)
- [api-sample.json:20-30](file://dashboard/public/data/api-sample.json#L20-L30)

### Per-Class Metrics Presentation
The per-class breakdown table shows:

| Column | Meaning |
|---|---|
| Class | Traffic class name mapped from the internal key. |
| Precision | Proportion of predicted instances of the class that are correct. |
| Recall | Proportion of actual instances of the class that were correctly predicted. |
| F1-score | Harmonic mean of precision and recall. |
| Support | Number of true instances of the class in the evaluation set. |

When support is zero, the dashboard displays dashes for precision, recall, and F1. This occurs for the legitimate class in the API sample because no legitimate rows were sampled.

```mermaid
flowchart TD
ClassMetrics["Per-class metrics array"] --> TableRows["One row per class"]
TableRows --> Metrics["Precision, recall, F1"]
TableRows --> Support["Support count"]
Support --> ZeroCheck{"Support equals zero?"}
ZeroCheck --> |Yes| Dashes["Display dash values"]
ZeroCheck --> |No| Numbers["Display formatted scores"]
```

**Diagram sources**
- [App.tsx:1113-1135](file://dashboard/src/App.tsx#L1113-L1135)
- [api-sample.json:12-18](file://dashboard/public/data/api-sample.json#L12-L18)

**Section sources**
- [App.tsx:1113-1135](file://dashboard/src/App.tsx#L1113-L1135)
- [api-sample.json:12-18](file://dashboard/public/data/api-sample.json#L12-L18)

### Distinction Between Baseline Evaluation and Live API Sample Results
The dashboard makes the distinction explicit through UI text, tabs, and warnings:

| Aspect | Baseline Evaluation | API Sample Evaluation |
|---|---|---|
| Dataset | Original saved held-out test split. | Separate 1,000-row attack-only sample. |
| Legitimate traffic | Included in evaluation. | Not included. |
| Purpose | Full six-class evaluation artifact. | Small sample evaluation of API behavior. |
| Comparison | Should be used as the main reference for model performance. | Must not be confused with the held-out baseline. |
| Metrics interpretation | Reflects model performance on the saved test split. | Reflects performance on a limited, skewed subset. |

Users should treat the baseline as the authoritative evaluation of the saved model’s generalization on the held-out test split. The API sample is useful for inspecting how the model behaves on a small, controlled set of attack traffic, but it does not prove real-world detection capability.

**Section sources**
- [App.tsx:1063-1096](file://dashboard/src/App.tsx#L1063-L1096)
- [baseline.json:1-6](file://dashboard/public/data/baseline.json#L1-L6)
- [api-sample.json:1-9](file://dashboard/public/data/api-sample.json#L1-L9)

### Understanding Model Limitations and Performance Characteristics
The dashboard provides guidance on interpreting model outputs and evaluation figures:

- The model is a research prototype and should not be used as the sole security control.
- Class imbalance can make overall accuracy look high while minority attack classes have lower recall and F1.
- False negatives are possible; a prediction is not proof that traffic is safe or malicious.
- Feature quality matters; inputs must come from the expected feature extraction process.
- Categorical features use a frozen vocabulary; unseen values may be rejected.
- Evaluation scopes differ; baseline and API sample results are not interchangeable.

These limitations are presented in the “About & limitations” section and are reinforced by the evaluation scope banners and footnotes in the performance viewer.

**Section sources**
- [App.tsx:1207-1230](file://dashboard/src/App.tsx#L1207-L1230)

## Dependency Analysis
The performance viewer depends on several shared pieces of code and data:

- `App.tsx` loads both evaluation JSON files and renders the `Performance` component.
- `modelMetadata.ts` provides class ID mappings and feature metadata used elsewhere in the dashboard.
- `batchTools.ts` provides number formatting and distribution utilities.
- `baseline.json` and `api-sample.json` provide the actual evaluation artifacts.

```mermaid
graph LR
App_tsx["App.tsx"] --> Baseline_json["baseline.json"]
App_tsx --> ApiSample_json["api-sample.json"]
App_tsx --> ModelMetadata_tsx["modelMetadata.ts"]
App_tsx --> BatchTools_tsx["batchTools.ts"]
ModelMetadata_tsx --> ClassIds["Class ID mapping"]
BatchTools_tsx --> FormatCount["Number formatting"]
```

**Diagram sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:70-72](file://dashboard/src/batchTools.ts#L70-L72)

**Section sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1167](file://dashboard/src/App.tsx#L1042-L1167)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:70-72](file://dashboard/src/batchTools.ts#L70-L72)

## Performance Considerations
The performance viewer is primarily a static visualization layer over precomputed evaluation artifacts. Its rendering cost is dominated by:

- Parsing two small JSON files.
- Rendering a per-class table with six rows.
- Rendering a 6x6 confusion matrix.
- Computing maximum cell intensity for heatmap-style coloring.

Because the evaluation data is precomputed and embedded under `/data`, the viewer does not perform heavy computation at runtime. Users should focus on interpreting the evaluation scope rather than worrying about dashboard performance.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their likely causes:

| Symptom | Likely Cause | Resolution |
|---|---|---|
| No evaluation data appears | `/data/baseline.json` or `/data/api-sample.json` failed to load. | Check network requests and verify that the static data files exist. |
| Error message about loading saved evaluation data | One of the JSON files returned a non-OK HTTP status. | Inspect the error message shown by the dashboard and confirm file availability. |
| Legitimate class shows dashes in API sample view | The API sample contains zero legitimate rows. | Treat this as expected; the legitimate class has no support in this sample. |
| Baseline and API sample metrics look very different | They evaluate different datasets with different distributions. | Use the baseline as the main evaluation reference; do not compare them as equivalent. |
| Confusion matrix looks sparse | Some classes have few samples or many misclassifications. | Inspect per-class support and confusion matrix rows/columns for details. |

**Section sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1072-1096](file://dashboard/src/App.tsx#L1072-L1096)
- [App.tsx:1123-1135](file://dashboard/src/App.tsx#L1123-L1135)

## Conclusion
The Model Performance Viewer provides a clear, source-traceable presentation of saved evaluation results for the MQTTGuard classifier. It separates the authoritative held-out baseline evaluation from a smaller API sample evaluation, making the differences explicit through UI labels, warnings, and contextual notes.

Users should interpret:

- Accuracy, macro F1, and balanced accuracy within the selected evaluation scope.
- Per-class precision, recall, F1, and support as indicators of how well each traffic class is handled.
- The confusion matrix as a detailed view of classification errors across all six classes.
- Baseline metrics as the primary reference for model performance.
- API sample metrics as a focused inspection of attack-only behavior, not a replacement for the held-out evaluation.

This design helps users understand both model capabilities and limitations without conflating offline evaluation with online inference performance.