# Attack Categories Reference

<cite>
**Referenced Files in This Document**
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [README.md](file://recovery/mqqset_original/Data/README.md)
- [class_supports.json](file://models/rf_baseline_seed7/20261015_151127/class_supports.json)
- [confusion_matrix.csv](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv)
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
This document explains the six traffic classification categories used by MQTTGuard: Legitimate, Slowite, DoS, Malformed, Flood, and Bruteforce. It describes what each category represents in the dataset, how it appears in the dashboard, how colors are applied consistently, and how these labels relate to the underlying machine learning model.

The categories are not a complete security taxonomy. They are the label names learned by the saved Random Forest classifier from the training data. A prediction means “the feature vector most closely matches one of these six trained classes,” not necessarily a final incident verdict or severity score.

## Project Structure
The attack categories reference is implemented primarily in the dashboard frontend. The category definitions, numeric class IDs, and feature metadata live in TypeScript files that the React application uses to render the Attack categories page, prediction results, batch analysis, and evaluation views.

```mermaid
graph TB
Dashboard["Dashboard Frontend<br/>React Application"] --> AppTSX["App.tsx<br/>Category list, AttackCategories page"]
Dashboard --> ModelMetadata["modelMetadata.ts<br/>classIds, features"]
Dashboard --> BatchTools["batchTools.ts<br/>classOrder, batch summaries"]
AppTSX --> ModelMetadata
BatchTools --> ModelMetadata
```

**Diagram sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

## Core Components
The core components for this reference section are:

| Component | Responsibility | Key Evidence |
|---|---|---|
| Category definition array | Defines the six display names, internal keys, descriptions, and color tones | [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80) |
| Class ID mapping | Maps category keys to integer class IDs used by the model and dashboard | [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11) |
| Attack categories page | Renders the reference cards with symbol, class number, key, description, and model output label | [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203) |
| Batch ordering utility | Uses `classIds` to sort predictions consistently across batch tools | [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42) |
| Dataset documentation | Documents the original PCAP and CSV sources for the six categories | [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46) |
| Training support counts | Shows how many samples per class were available for training and testing | [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32) |

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)

## Architecture Overview
The classification system connects three layers:

1. **Dataset layer:** The original MQTT traffic dataset contains legitimate behavior and five attack types. These are captured as PCAP files and converted into CSV feature tables.
2. **Model layer:** A saved Random Forest pipeline was trained on those labeled CSV features. Each row has a ground-truth class such as `legitimate`, `slowite`, `dos`, `malformed`, `flood`, or `bruteforce`.
3. **Dashboard layer:** The frontend displays the six categories, maps their string labels to numeric IDs, and renders consistent visual indicators.

```mermaid
flowchart TD
PCAP["PCAP Traffic<br/>Legitimate + Attacks"] --> CSV["CSV Feature Tables<br/>labeled rows"]
CSV --> RF["Saved Random Forest Model"]
RF --> API["Prediction Output<br/>label + class_id"]
API --> Dashboard["Dashboard UI<br/>Attack categories page"]
Dashboard --> User["Analyst Interpretation"]
```

**Diagram sources**
- [README.md:33-56](file://recovery/mqqset_original/Data/README.md#L33-L56)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)

## Detailed Component Analysis

### Legitimate
- **Display name:** Legitimate
- **Internal key:** `legitimate`
- **Class ID:** 3
- **Color tone:** green
- **Definition:** Expected MQTT communication with no detected anomaly.
- **Behavioral characteristics:** Represents normal MQTT broker-client interactions captured in the dataset. In the dashboard, it is marked with a checkmark symbol and treated as the baseline class rather than an attack.
- **Security implications:** A Legitimate prediction suggests the observed feature vector resembles normal MQTT usage in the training distribution. It does not prove safety; it only indicates similarity to the legitimate class.
- **Training context:** Legitimate traffic dominates the dataset. Its large sample count makes overall accuracy appear high even when minority attack classes have lower recall.
- **Dashboard representation:** Green dot, green index badge, green tag, and a checkmark symbol on the Attack categories card.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [class_supports.json:17-20](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L17-L20)

### Slowite
- **Display name:** Slowite
- **Internal key:** `slowite`
- **Class ID:** 5
- **Color tone:** blue
- **Definition:** Slow-rate MQTT connection behavior.
- **Behavioral characteristics:** Captures connections or MQTT sessions that exhibit unusually slow timing or pacing compared to normal traffic. The dataset source is labeled `SlowITe` in the original repository documentation.
- **Security implications:** Slow behavior can be benign (misconfigured clients, constrained devices) or part of reconnaissance, resource exhaustion, or evasion techniques. Analysts should inspect timing-related features and session duration.
- **Training context:** The class has moderate but limited support compared to legitimate traffic. Confusion with other classes may occur when timing patterns overlap.
- **Dashboard representation:** Blue dot, blue index badge, blue tag, and an exclamation symbol.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:27-31](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L27-L31)

### DoS
- **Display name:** DoS
- **Internal key:** `dos`
- **Class ID:** 1
- **Color tone:** red
- **Definition:** Denial-of-service traffic patterns.
- **Behavioral characteristics:** Represents traffic intended to degrade or disrupt MQTT service availability. In the original dataset documentation, this category corresponds to the `DoS attack` folder.
- **Security implications:** A DoS prediction signals potentially disruptive behavior. However, because legitimate traffic is heavily represented, false positives and false negatives must be investigated through additional telemetry.
- **Training context:** The DoS class has substantially more samples than some other attack classes, which influences model performance and confusion patterns.
- **Dashboard representation:** Red dot, red index badge, red tag, and an exclamation symbol.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:7-11](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L7-L11)

### Malformed
- **Display name:** Malformed
- **Internal key:** `malformed`
- **Class ID:** 4
- **Color tone:** amber
- **Definition:** Malformed or protocol-invalid MQTT traffic.
- **Behavioral characteristics:** Captures packets or MQTT frames that do not conform to expected protocol structure or values. This aligns with the `Malformed data` dataset folder.
- **Security implications:** Malformed traffic may indicate buggy clients, fuzzing, protocol probing, or malformed-packet attacks. It requires careful inspection because malformed inputs can also arise from capture or preprocessing artifacts.
- **Training context:** The class has limited support relative to legitimate traffic, so its precision and recall depend strongly on feature quality and preprocessing consistency.
- **Dashboard representation:** Amber dot, amber index badge, amber tag, and an exclamation symbol.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:22-26](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L22-L26)

### Flood
- **Display name:** Flood
- **Internal key:** `flood`
- **Class ID:** 2
- **Color tone:** purple
- **Definition:** High-volume flooding behavior.
- **Behavioral characteristics:** Represents high-rate or high-volume MQTT traffic designed to overwhelm brokers, clients, or network resources.
- **Security implications:** A Flood prediction suggests volumetric abuse. Analysts should correlate with volume-based features, request rates, and broker load metrics.
- **Training context:** The Flood class has very small support compared to legitimate traffic, making it especially sensitive to sampling and feature extraction differences.
- **Dashboard representation:** Purple dot, purple index badge, purple tag, and an exclamation symbol.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:12-16](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L12-L16)

### Bruteforce
- **Display name:** Bruteforce
- **Internal key:** `bruteforce`
- **Class ID:** 0
- **Color tone:** orange
- **Definition:** Repeated credential-guessing behavior.
- **Behavioral characteristics:** Captures repeated authentication attempts or credential probing against MQTT endpoints.
- **Security implications:** A Bruteforce prediction indicates possible unauthorized access attempts. Analysts should inspect authentication-related features, username/topic patterns, and account lockout policies.
- **Training context:** The class has moderate support but remains a minority class compared to legitimate traffic.
- **Dashboard representation:** Orange dot, orange index badge, orange tag, and an exclamation symbol.

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:2-6](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L2-L6)

### Color-Coding System
The dashboard uses a consistent color system tied to each category’s `tone`:

| Category | Key | Tone | Visual Meaning |
|---|---|---|---|
| Legitimate | `legitimate` | green | Normal or expected MQTT behavior |
| Slowite | `slowite` | blue | Slow-rate connection behavior |
| DoS | `dos` | red | Denial-of-service patterns |
| Malformed | `malformed` | amber | Protocol-invalid or malformed traffic |
| Flood | `flood` | purple | High-volume flooding behavior |
| Bruteforce | `bruteforce` | orange | Credential-guessing behavior |

The tone is applied to:
- Category list entries in the overview panel
- Category cards on the Attack categories page
- Prediction result tags
- Index badges and dots

```mermaid
flowchart TD
CategoryArray["categories array<br/>name, key, description, tone"] --> AttackPage["AttackCategories component"]
CategoryArray --> PredictionResult["Prediction result tag"]
CategoryArray --> OverviewList["Overview class list"]
ClassIds["classIds mapping"] --> AttackPage
ClassIds --> BatchTools["batchTools classOrder"]
```

**Diagram sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

### Relationship to Machine Learning Training Objectives
The six categories define the supervised learning task:

- **Input:** 33 named features extracted from TCP and MQTT packet fields.
- **Target:** One of six class labels: `bruteforce`, `dos`, `flood`, `legitimate`, `malformed`, `slowite`.
- **Model:** Saved Random Forest pipeline.
- **Output:** A predicted label string and a numeric `class_id`.

The dashboard enforces this contract by:
- Using `classIds` to map category keys to numeric IDs.
- Rendering the predicted label and class ID together.
- Sorting batch results using `classOrder`, derived from `classIds`.

```mermaid
sequenceDiagram
participant Analyst as "Analyst"
participant Dashboard as "Dashboard UI"
participant Metadata as "modelMetadata.ts"
participant Batch as "batchTools.ts"
participant Model as "Saved Random Forest"
Analyst->>Dashboard : Open Attack categories page
Dashboard->>Metadata : Read classIds and features
Dashboard->>Batch : Use classOrder for consistent sorting
Dashboard-->>Analyst : Render six category cards with tone and class number
Analyst->>Dashboard : Submit feature vector
Dashboard->>Model : POST /predict
Model-->>Dashboard : {prediction, class_id}
Dashboard-->>Analyst : Display label and numeric class ID
```

**Diagram sources**
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

**Section sources**
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)

### Interpreting Classification Results
Use this guidance when reading dashboard outputs:

1. **Check both label and class ID.** The label identifies the category; the class ID confirms the numeric mapping defined by `classIds`.
2. **Treat predictions as classifications, not confidence scores.** The dashboard explicitly states that model output is not a severity score, confidence estimate, or automated incident verdict.
3. **Consider class imbalance.** Legitimate traffic is overwhelmingly larger than attack traffic. Overall accuracy can be misleading.
4. **Inspect confusion patterns.** Some classes are confused with others, especially when feature distributions overlap.
5. **Validate input features.** The frozen preprocessing pipeline expects exact categorical values where applicable. Unexpected values may be rejected or produce unreliable predictions.
6. **Correlate with operational context.** A single prediction should not replace human review, broker logs, rate limits, authentication monitoring, or other security controls.

```mermaid
flowchart TD
Start(["Received Prediction"]) --> CheckLabel["Read prediction label and class_id"]
CheckLabel --> Context["Review dataset label and feature context"]
Context --> Imbalance{"Is legitimate traffic dominant?"}
Imbalance --> |Yes| Caution["Treat high accuracy cautiously"]
Imbalance --> |No| Continue["Proceed with normal caution"]
Caution --> InspectConfusion["Inspect confusion matrix and class support"]
Continue --> InspectConfusion
InspectConfusion --> Operational["Add operational evidence<br/>logs, rate limits, auth events"]
Operational --> Decision["Human-reviewed decision"]
```

**Diagram sources**
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)

**Section sources**
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)

## Dependency Analysis
The category system depends on shared metadata rather than duplicated definitions:

- `App.tsx` defines the user-facing category list with display names, keys, descriptions, and tones.
- `modelMetadata.ts` defines the canonical mapping from category keys to numeric class IDs.
- `batchTools.ts` derives a stable class order from `classIds`.
- The dataset README documents the original six category folders.
- The model artifacts show training/test support and confusion relationships among the same six classes.

```mermaid
graph LR
AppTSX["App.tsx"] --> ModelMetadata["modelMetadata.ts"]
BatchTools["batchTools.ts"] --> ModelMetadata
DatasetDoc["README.md"] --> Classes["Six dataset classes"]
ModelSupport["class_supports.json"] --> Classes
Confusion["confusion_matrix.csv"] --> Classes
ModelMetadata --> Classes
```

**Diagram sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)

**Section sources**
- [App.tsx:73-80](file://dashboard/src/App.tsx#L73-L80)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)
- [README.md:33-46](file://recovery/mqqset_original/Data/README.md#L33-L46)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)

## Performance Considerations
- **Class imbalance:** Legitimate traffic vastly outnumbers attack traffic. This can inflate overall accuracy while reducing recall for minority classes.
- **Minority-class risk:** Small-support classes such as Flood are particularly sensitive to sampling and feature extraction changes.
- **Confusion patterns:** The confusion matrix shows cross-class misclassifications, especially between legitimate and certain attack classes.
- **Feature compatibility:** Categorical features use a frozen vocabulary. Unseen values may be rejected or produce less reliable predictions.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues when interpreting or working with attack categories:

| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Prediction shows a label but no meaningful confidence | The API returns only label and class ID | Treat the result as a classification, not a probability |
| Many rows classified as Legitimate | Legitimate class dominates the dataset | Review per-class metrics, confusion matrix, and class support |
| Minority attack class performs poorly | Limited training samples | Investigate feature quality, augmentation, and deployment-specific data |
| Input validation rejects a value | Unknown or incompatible categorical value | Use the exact category values expected by the saved preprocessing pipeline |
| Batch results appear unordered | Class ordering depends on `classIds` | Verify `classIds` and `classOrder` are consistent |

**Section sources**
- [App.tsx:1186-1203](file://dashboard/src/App.tsx#L1186-L1203)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [batchTools.ts:42](file://dashboard/src/batchTools.ts#L42)
- [class_supports.json:1-32](file://models/rf_baseline_seed7/20261015_151127/class_supports.json#L1-L32)
- [confusion_matrix.csv:1-7](file://models/rf_baseline_seed7/20261015_151127/confusion_matrix.csv#L1-L7)

## Conclusion
MQTTGuard’s attack categories reference defines six trained classes: Legitimate, Slowite, DoS, Malformed, Flood, and Bruteforce. Each category has a display name, internal key, numeric class ID, color tone, and short behavioral description. The dashboard applies these consistently across the Attack categories page, prediction results, and batch analysis.

Because the classifier is trained on a dataset dominated by legitimate traffic, users should interpret predictions carefully. A category label indicates similarity to one of the six learned classes, not a definitive security verdict. Combine dashboard outputs with operational evidence, class support information, confusion patterns, and human review before taking action.

[No sources needed since this section summarizes without analyzing specific files]