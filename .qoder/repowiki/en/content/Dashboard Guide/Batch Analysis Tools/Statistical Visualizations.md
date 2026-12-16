# Statistical Visualizations

<cite>
**Referenced Files in This Document**
- [App.tsx](file://dashboard/src/App.tsx)
- [batchTools.ts](file://dashboard/src/batchTools.ts)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [styles.css](file://dashboard/src/styles.css)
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
This document explains the statistical visualization components used for batch analysis in the MQTTGuard dashboard. It focuses on:
- Attack distribution charts that show frequency counts and percentages for each attack category.
- Class distribution metrics, including accuracy, macro F1 score, and balanced accuracy.
- The per-record result table with pagination-style row capping and class label display.
- Data transformation functions that convert raw batch results into visualization-ready formats, including percentage calculations, sorting, and filtering.

The visualizations are implemented in the React frontend and consume a batch prediction response from the backend. The dashboard transforms this response into summary metrics, bar charts, and tables suitable for inspection.

## Project Structure
The relevant implementation lives under the dashboard frontend:
- `dashboard/src/App.tsx` contains the UI components for batch analysis, distribution charts, performance metrics, and result tables.
- `dashboard/src/batchTools.ts` provides data transformation utilities, type definitions, and formatting helpers.
- `dashboard/src/modelMetadata.ts` defines model class IDs and feature metadata.
- `dashboard/src/styles.css` styles the batch chart bars and tables.

```mermaid
graph TB
App["App.tsx<br/>BatchAnalysis, DistributionChart, Performance"] --> BatchTools["batchTools.ts<br/>Distribution builders, formatters, types"]
App --> ModelMetadata["modelMetadata.ts<br/>classIds, features"]
App --> Styles["styles.css<br/>Batch chart and table styling"]
```

**Diagram sources**
- [App.tsx:781-1040](file://dashboard/src/App.tsx#L781-L1040)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [styles.css:472-490](file://dashboard/src/styles.css#L472-L490)

**Section sources**
- [App.tsx:781-1040](file://dashboard/src/App.tsx#L781-L1040)
- [batchTools.ts:1-121](file://dashboard/src/batchTools.ts#L1-L121)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [styles.css:472-490](file://dashboard/src/styles.css#L472-L490)

## Core Components
The core visualization components for batch analysis include:
- `BatchAnalysis`: Uploads a CSV, calls the batch endpoint, displays summary metrics, distribution charts, and per-record results.
- `DistributionChart`: Renders horizontal bar charts for either all six classes or only suspicious attack categories.
- `Performance`: Displays saved evaluation metrics (accuracy, macro F1, balanced accuracy), per-class precision/recall/F1, and confusion matrix.
- `AttackCategories`: Documents the six supported traffic classes.

Key data transformation utilities:
- `classDistribution`: Produces distribution bars for all six classes, using classified records as the denominator.
- `attackDistribution`: Produces distribution bars for five attack classes, excluding legitimate, using suspicious records as the denominator.
- `resultsTableRows`: Caps displayed rows to a maximum for readability.
- `percentOf`, `formatCount`, `formatSeconds`: Formatting helpers used across charts and tables.

**Section sources**
- [App.tsx:781-1040](file://dashboard/src/App.tsx#L781-L1040)
- [batchTools.ts:37-121](file://dashboard/src/batchTools.ts#L37-L121)

## Architecture Overview
The batch analysis workflow connects the frontend UI to the backend batch API and then renders statistical summaries.

```mermaid
sequenceDiagram
participant User as "User"
participant App as "App.tsx<br/>BatchAnalysis"
participant Backend as "Backend /predict/batch"
participant Tools as "batchTools.ts"
participant Chart as "App.tsx<br/>DistributionChart"
User->>App : Select CSV file
App->>App : validateCsvFile(file)
App->>Backend : POST /predict/batch?file_name=...
Backend-->>App : JSON BatchSummary
App->>Tools : classDistribution(summary)
App->>Tools : attackDistribution(summary)
App->>Chart : Render all-six-class bars
App->>Chart : Render attack-only bars
App->>Tools : resultsTableRows(summary)
App->>App : Render results table
```

**Diagram sources**
- [App.tsx:802-848](file://dashboard/src/App.tsx#L802-L848)
- [App.tsx:928-971](file://dashboard/src/App.tsx#L928-L971)
- [batchTools.ts:74-94](file://dashboard/src/batchTools.ts#L74-L94)

## Detailed Component Analysis

### Attack Distribution Charts
The attack distribution chart shows frequency counts and percentages for each attack category: Slowite, DoS, Malformed, Flood, Bruteforce. Legitimate is intentionally excluded from this view because it is not an attack.

Implementation details:
- `attackDistribution` filters out the legitimate class and maps remaining classes to distribution bars.
- Percentages are calculated relative to `summary.suspicious_records`, not total classified records.
- `DistributionChart` renders horizontal bars with class labels, counts, and percentages.
- Class tones are derived from the local categories list, mapping keys like `slowite`, `dos`, `malformed`, `flood`, `bruteforce` to colors.

```mermaid
flowchart TD
Start(["Input: BatchSummary"]) --> Filter["Filter out 'legitimate'"]
Filter --> MapBars["Map each attack class to {name, count, percent}"]
MapBars --> Denom["Denominator = summary.suspicious_records"]
Denom --> Bars["Return DistributionBar[]"]
Bars --> Render["DistributionChart renders bars"]
```

**Diagram sources**
- [batchTools.ts:82-90](file://dashboard/src/batchTools.ts#L82-L90)
- [App.tsx:1004-1040](file://dashboard/src/App.tsx#L1004-L1040)

**Section sources**
- [batchTools.ts:82-90](file://dashboard/src/batchTools.ts#L82-L90)
- [App.tsx:936-943](file://dashboard/src/App.tsx#L936-L943)
- [App.tsx:1004-1040](file://dashboard/src/App.tsx#L1004-L1040)

### Class Distribution Metrics
The class distribution chart includes all six classes: Legitimate, Slowite, DoS, Malformed, Flood, Bruteforce. Percentages are calculated relative to `summary.classified_records`.

Implementation details:
- `classDistribution` iterates over `classOrder`, which is derived from `classIds` and sorted by numeric ID.
- Each class gets a count from `summary.prediction_counts`, defaulting to zero if missing.
- Percentages use `percentOf(count, summary.classified_records)`.

```mermaid
flowchart TD
Start(["Input: BatchSummary"]) --> Order["Use classOrder from classIds"]
Order --> Count["Lookup count per class in prediction_counts"]
Count --> Percent["percentOf(count, classified_records)"]
Percent --> Output["Return DistributionBar[]"]
```

**Diagram sources**
- [batchTools.ts:41-42](file://dashboard/src/batchTools.ts#L41-L42)
- [batchTools.ts:74-80](file://dashboard/src/batchTools.ts#L74-L80)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)

**Section sources**
- [batchTools.ts:41-42](file://dashboard/src/batchTools.ts#L41-L42)
- [batchTools.ts:74-80](file://dashboard/src/batchTools.ts#L74-L80)
- [modelMetadata.ts:4-11](file://dashboard/src/modelMetadata.ts#L4-L11)
- [App.tsx:928-935](file://dashboard/src/App.tsx#L928-L935)

### Result Table Display and Pagination Controls
The result table shows individual prediction results with:
- Row number
- Dataset label (if detected)
- Status: Classified or Rejected
- Prediction label mapped via `classLabel`
- Class ID
- Rejection reason

Pagination behavior:
- The table uses a fixed cap defined by `maximumTableRows` (200).
- `resultsTableRows` returns the first N rows from `summary.records`.
- A footnote indicates how many returned records are shown versus how many were returned by the API, and whether the table was capped.

Confidence indicators:
- The single-row prediction interface explicitly states that no confidence score is provided by the API.
- Batch results do not include confidence; they show classification status and rejection reasons.

```mermaid
flowchart TD
Start(["BatchSummary.records"]) --> Slice["Slice first maximumTableRows"]
Slice --> MapRow["Map record to table row"]
MapRow --> Label["Map prediction to classLabel"]
Label --> Render["Render table with row, label, status, prediction, class_id, reason"]
Render --> Footnote["Show footnote about returned vs total records and cap"]
```

**Diagram sources**
- [batchTools.ts:40](file://dashboard/src/batchTools.ts#L40)
- [batchTools.ts:92-94](file://dashboard/src/batchTools.ts#L92-L94)
- [App.tsx:945-971](file://dashboard/src/App.tsx#L945-L971)

**Section sources**
- [batchTools.ts:40](file://dashboard/src/batchTools.ts#L40)
- [batchTools.ts:92-94](file://dashboard/src/batchTools.ts#L92-L94)
- [App.tsx:945-971](file://dashboard/src/App.tsx#L945-L971)

### Data Transformation Functions
The following functions transform raw batch results into visualization-ready formats:

- `validateCsvFile`: Validates file presence, extension, size, and upload limit.
- `percentOf`: Computes percentage safely when total is greater than zero.
- `formatCount`: Formats numbers using locale-aware formatting.
- `formatSeconds`: Formats processing time in milliseconds, seconds, or minutes/seconds.
- `classDistribution`: Builds distribution bars for all six classes.
- `attackDistribution`: Builds distribution bars for attack classes only.
- `resultsTableRows`: Caps displayed rows for readability.
- `buildResultsCsv`: Generates downloadable CSV from batch results.
- `resultFileName`: Derives a predictable filename for downloaded predictions.

```mermaid
flowchart TD
Input["Raw BatchSummary"] --> Validate["validateCsvFile(file)"]
Input --> ClassDist["classDistribution(summary)"]
Input --> AttackDist["attackDistribution(summary)"]
Input --> Rows["resultsTableRows(summary)"]
Input --> Csv["buildResultsCsv(summary)"]
ClassDist --> Bars["DistributionBar[]"]
AttackDist --> AttackBars["DistributionBar[]"]
Rows --> Table["Table rows"]
Csv --> Download["CSV blob download"]
```

**Diagram sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [batchTools.ts:58-72](file://dashboard/src/batchTools.ts#L58-L72)
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)
- [batchTools.ts:101-120](file://dashboard/src/batchTools.ts#L101-L120)

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [batchTools.ts:58-72](file://dashboard/src/batchTools.ts#L58-L72)
- [batchTools.ts:74-99](file://dashboard/src/batchTools.ts#L74-L99)
- [batchTools.ts:101-120](file://dashboard/src/batchTools.ts#L101-L120)

### Performance Metrics Visualization
The performance section displays:
- Accuracy
- Macro F1 score
- Balanced accuracy
- Per-class precision, recall, F1-score, and support
- Confusion matrix

These metrics come from saved evaluation artifacts loaded at startup and are presented with explicit scope context (baseline vs API sample).

```mermaid
flowchart TD
Load["Load baseline.json and api-sample.json"] --> Scope{"Evaluation scope"}
Scope --> |Baseline| ShowBaseline["Show accuracy, macro_f1, balanced_accuracy"]
Scope --> |API Sample| ShowSample["Show accuracy, macro_f1, balanced_accuracy + sample outcomes"]
ShowBaseline --> PerClass["Per-class precision, recall, F1, support"]
ShowSample --> PerClass
PerClass --> Matrix["Confusion matrix heatmap"]
```

**Diagram sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1168](file://dashboard/src/App.tsx#L1042-L1168)

**Section sources**
- [App.tsx:143-171](file://dashboard/src/App.tsx#L143-L171)
- [App.tsx:1042-1168](file://dashboard/src/App.tsx#L1042-L1168)

## Dependency Analysis
The visualization layer depends on:
- `modelMetadata.ts` for class IDs and feature metadata.
- `batchTools.ts` for data transformation and formatting.
- `styles.css` for visual presentation of charts and tables.

```mermaid
graph LR
ModelMetadata["modelMetadata.ts"] --> App["App.tsx"]
BatchTools["batchTools.ts"] --> App
Styles["styles.css"] --> App
```

**Diagram sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [styles.css:472-490](file://dashboard/src/styles.css#L472-L490)

**Section sources**
- [App.tsx:1-18](file://dashboard/src/App.tsx#L1-L18)
- [batchTools.ts:1-42](file://dashboard/src/batchTools.ts#L1-L42)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [styles.css:472-490](file://dashboard/src/styles.css#L472-L490)

## Performance Considerations
- The result table caps displayed rows to improve readability and reduce rendering overhead for large datasets.
- Processing time and throughput are summarized in the batch summary metrics.
- Percentage calculations guard against division by zero.
- File validation prevents oversized uploads and ensures correct CSV format.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their handling:
- Invalid or empty CSV files: `validateCsvFile` returns descriptive errors.
- Unreadable batch API responses: Error messages indicate parsing failures and HTTP status.
- Missing dataset labels: The UI notes when no recognized label column is present.
- Rejected records: A dedicated panel lists rejected rows and reasons reported by the preprocessing pipeline.
- No confidence scores: The single-row prediction interface clarifies that confidence is not provided by the API.

**Section sources**
- [batchTools.ts:44-52](file://dashboard/src/batchTools.ts#L44-L52)
- [App.tsx:802-835](file://dashboard/src/App.tsx#L802-L835)
- [App.tsx:903-916](file://dashboard/src/App.tsx#L903-L916)
- [App.tsx:974-997](file://dashboard/src/App.tsx#L974-L997)
- [App.tsx:685-685](file://dashboard/src/App.tsx#L685-L685)

## Conclusion
The statistical visualization components in the MQTTGuard dashboard provide clear insights into batch prediction outcomes:
- Attack distribution charts focus on anomaly categories and compute percentages relative to suspicious records.
- Class distribution charts cover all six classes and compute percentages relative to classified records.
- The result table offers a readable, capped view of per-record predictions with class labels and rejection reasons.
- Data transformation utilities ensure robust formatting, safe percentage calculations, and consistent ordering based on model class IDs.
- Performance metrics visualize accuracy, macro F1, balanced accuracy, per-class metrics, and confusion matrices with explicit evaluation scope.

These components together enable analysts to inspect batch inference results effectively while understanding the limitations and context of the underlying model outputs.