# Feature Input Form

<cite>
**Referenced Files in This Document**
- [App.tsx](file://dashboard/src/App.tsx)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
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
This document explains the feature input form used by the MQTTGuard prediction interface. The form collects 33 model features, groups them into logical sections, renders interactive inputs, validates values against the saved model schema, and submits a JSON payload to the local prediction API. It supports three input behaviors:

- Numeric inputs for continuous or integer values.
- Text inputs for categorical string values.
- Mixed-type fields where users can choose between numeric or string values.

It also documents how CSV row loading interacts with manual entry, how raw values are preserved, and what validation rules apply before a prediction request is sent.

## Project Structure
The feature input form lives in the dashboard frontend. The relevant implementation is split across three files:

| File | Responsibility |
| --- | --- |
| `dashboard/src/App.tsx` | Prediction page state, grouping logic, CSV loading, validation, submission, and field rendering. |
| `dashboard/src/modelMetadata.ts` | Model feature definitions, input kinds, numeric kinds, known categories, examples, and missing-value defaults. |
| `dashboard/src/csvTools.ts` | Streaming CSV parsing, header validation, row selection, and mapping CSV rows to feature values and types. |

```mermaid
graph TB
App["App.tsx<br/>Prediction component"] --> Metadata["modelMetadata.ts<br/>Feature schema"]
App --> CsvTools["csvTools.ts<br/>CSV reader + mapper"]
CsvTools --> Metadata
App --> Backend["Local /predict API"]
```

**Diagram sources**
- [App.tsx:418-779](file://dashboard/src/App.tsx#L418-L779)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

**Section sources**
- [App.tsx:418-779](file://dashboard/src/App.tsx#L418-L779)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)
- [csvTools.ts:1-200](file://dashboard/src/csvTools.ts#L1-L200)

## Core Components
The feature input form is built from these core pieces:

1. **Feature metadata**: Defines each of the 33 features, including name, input kind, numeric kind, category count, known values, examples, and missing fill value.
2. **Grouping logic**: Organizes features into three UI groups: TCP FEATURES, MQTT CONNECTION, and MQTT PACKET.
3. **Field renderer**: Renders either a select dropdown for low-cardinality categories or an input for free-form values. Mixed-type fields expose a type selector.
4. **CSV loader**: Reads one CSV row, maps headers to feature names, infers or preserves value kinds, and reports missing/imputed/invalid fields.
5. **Validation pipeline**: Enforces required fields, numeric constraints, integer vs float constraints, and known-category restrictions.
6. **Submission handler**: Builds a JSON object of scalar values and posts it to `/predict`.

**Section sources**
- [modelMetadata.ts:13-64](file://dashboard/src/modelMetadata.ts#L13-L64)
- [App.tsx:431-435](file://dashboard/src/App.tsx#L431-L435)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [App.tsx:480-551](file://dashboard/src/App.tsx#L480-L551)

## Architecture Overview
The prediction workflow connects user interaction, feature metadata, CSV tools, and the backend API.

```mermaid
sequenceDiagram
participant User as "User"
participant Form as "Prediction component"
participant Field as "FeatureField"
participant Csv as "csvTools.ts"
participant Meta as "modelMetadata.ts"
participant Api as "/predict API"
User->>Form : Select CSV file and row number
Form->>Csv : readCsvSample(file, rowIndex)
Csv-->>Form : {headers, row, rowNumber}
Form->>Csv : mapCsvSample(headers, row)
Csv-->>Form : {values, valueKinds, missingFeatures, imputedFeatures, invalidFeatures, groundTruth}
Form->>Field : Render grouped feature fields
User->>Field : Edit values or switch mixed type
Field->>Form : onValueChange(name, value)
User->>Form : Submit form
Form->>Meta : Resolve feature schema per name
Form->>Form : Validate required, numeric, integer, known categories
Form->>Api : POST {features : {...}}
Api-->>Form : {prediction, class_id}
Form-->>User : Show classification result
```

**Diagram sources**
- [App.tsx:443-551](file://dashboard/src/App.tsx#L443-L551)
- [App.tsx:631-665](file://dashboard/src/App.tsx#L631-L665)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [modelMetadata.ts:13-64](file://dashboard/src/modelMetadata.ts#L13-L64)

## Detailed Component Analysis

### Feature Groups and Layout
The form divides the 33 features into three logical groups using prefix matching:

| Group | Prefix | Purpose |
| --- | --- | --- |
| TCP FEATURES | `tcp.` | TCP-level flags, timing, and length features. |
| MQTT CONNECTION | `mqtt.con` | Connection-level MQTT flags and configuration. |
| MQTT PACKET | `mqtt.` excluding `mqtt.con` | Packet-level MQTT message attributes. |

Each group displays its field count and renders a grid of feature fields.

```mermaid
flowchart TD
Start(["Render Prediction form"]) --> Groups["Compute groups:<br/>TCP FEATURES, MQTT CONNECTION, MQTT PACKET"]
Groups --> Filter["Filter features by prefix<br/>and exclude rule"]
Filter --> RenderGrid["Render feature-grid per group"]
RenderGrid --> End(["Fields ready for input"])
```

**Diagram sources**
- [App.tsx:431-435](file://dashboard/src/App.tsx#L431-L435)
- [App.tsx:631-654](file://dashboard/src/App.tsx#L631-L654)

**Section sources**
- [App.tsx:431-435](file://dashboard/src/App.tsx#L431-L435)
- [App.tsx:631-654](file://dashboard/src/App.tsx#L631-L654)

### Feature Schema and Data Types
Each feature has a schema that controls how the form behaves.

| Schema Property | Meaning |
| --- | --- |
| `name` | Canonical feature name used by the model and API. |
| `inputKind` | Required input type: `number`, `string`, or `mixed`. |
| `numericKind` | For numeric inputs: `integer` or `number`. |
| `categoryCount` | Number of observed categories; used for hints. |
| `knownValues` | Optional allowed values for low-cardinality features. |
| `examples` | Example values shown in placeholders. |
| `missingFillValue` | Default value when a CSV cell is blank. |

```mermaid
classDiagram
class ModelFeature {
+string name
+FeatureInputKind inputKind
+string numericKind
+number categoryCount
+JsonScalar missingFillValue
+JsonScalar[] knownValues
+JsonScalar[] examples
}
class JsonScalar {
}
class FeatureInputKind {
}
ModelFeature --> JsonScalar : "uses"
ModelFeature --> FeatureInputKind : "uses"
```

**Diagram sources**
- [modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)
- [modelMetadata.ts:25-64](file://dashboard/src/modelMetadata.ts#L25-L64)

**Section sources**
- [modelMetadata.ts:1-21](file://dashboard/src/modelMetadata.ts#L1-L21)
- [modelMetadata.ts:25-64](file://dashboard/src/modelMetadata.ts#L25-L64)

### Interactive Field Rendering
The `FeatureField` component decides how to render each feature:

- If the feature has known values for the current type, it renders a `<select>` dropdown.
- Otherwise, it renders an input:
  - Numeric mode uses `type="number"` unless CSV raw preservation is active.
  - String mode uses `type="text"`.
  - Mixed-mode fields show a type selector before the value input.

When the type selector changes for a mixed field, the component clears the existing value so the user enters a value compatible with the new type.

```mermaid
flowchart TD
Enter(["FeatureField receives feature, value, valueKind"]) --> DetermineKind["Determine effective kind:<br/>fixed or mixed"]
DetermineKind --> KnownCheck{"Known values exist<br/>for current kind?"}
KnownCheck --> |Yes| Select["Render select dropdown"]
KnownCheck --> |No| InputType["Render text or number input"]
InputType --> PreserveMode{"CSV raw preservation active?"}
PreserveMode --> |Yes| TextInput["Use text input even for numbers"]
PreserveMode --> |No| NumberInput["Use number input"]
Select --> Hint["Show category hint"]
TextInput --> Hint
NumberInput --> Hint
Hint --> Exit(["Field ready"])
```

**Diagram sources**
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)

**Section sources**
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)

### CSV Loading and Raw Value Preservation
CSV loading is separate from manual entry and has special behavior:

1. The user selects a CSV file and a data row number.
2. The tool reads only through the requested row.
3. Headers are validated for emptiness and duplicates.
4. Missing columns compared to the model schema cause an error.
5. Blank cells are mapped to the feature’s `missingFillValue` when defined.
6. For mixed-type features, the mapper chooses `string` if the value matches a known string category; otherwise it tries numeric parsing.
7. Invalid numeric values are recorded but preserved as raw strings so the user can correct them.

When CSV values are loaded, the form sets `preserveRawValue` to true. This prevents numeric inputs from being converted to native number inputs, preserving the original string representation.

```mermaid
flowchart TD
Start(["Load CSV row"]) --> ValidateRow["Validate row index"]
ValidateRow --> Stream["Stream CSV until target row"]
Stream --> ParseHeaders["Parse and validate headers"]
ParseHeaders --> MatchSchema["Match headers to model features"]
MatchSchema --> MapValues["Map row to values and kinds"]
MapValues --> Impute["Apply missingFillValue where blank"]
Impute --> DetectInvalid["Detect invalid numeric values"]
DetectInvalid --> Return["Return mapped sample"]
```

**Diagram sources**
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

**Section sources**
- [csvTools.ts:98-199](file://dashboard/src/csvTools.ts#L98-L199)
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:614-628](file://dashboard/src/App.tsx#L614-L628)

### Validation System
Before sending a prediction request, the form runs a multi-stage validation pipeline:

1. **Required fields**: All 33 feature names must have non-empty trimmed values.
2. **Feature lookup**: Each submitted name must exist in the feature schema.
3. **Type resolution**:
   - Fixed `number`: parse as finite number.
   - Fixed `string`: accept any non-empty string.
   - Mixed: use the selected value kind.
4. **Integer enforcement**: If `numericKind` is `integer`, fractional values are rejected.
5. **Known-category enforcement**:
   - For string fields, the value must match a known string category.
   - For numeric fields, the parsed numeric value must match a known numeric category.
6. **Payload construction**: Validated values become JSON scalars: strings or numbers.

```mermaid
flowchart TD
Submit(["Submit form"]) --> CheckEmpty["Check all 33 features are filled"]
CheckEmpty --> |Missing| ErrorRequired["Show required-fields error"]
CheckEmpty --> |Filled| BuildPayload["Build payload per feature"]
BuildPayload --> ResolveKind["Resolve input kind"]
ResolveKind --> TypeCheck{"Kind is string?"}
TypeCheck --> |Yes| StringKnown{"Known string category?"}
StringKnown --> |No| ErrorStringCategory["Reject unknown string category"]
StringKnown --> |Yes| NextField["Next feature"]
TypeCheck --> |No| ParseNumber["Parse as number"]
ParseNumber --> Finite{"Finite number?"}
Finite --> |No| ErrorNotNumber["Reject non-finite number"]
Finite --> |Yes| IntegerCheck{"Integer kind?"}
IntegerCheck --> |Yes| Whole{"Whole number?"}
Whole --> |No| ErrorNotInteger["Reject fractional integer"]
Whole --> |Yes| NumericKnown{"Known numeric category?"}
NumericKnown --> |No| ErrorNumericCategory["Reject unknown numeric category"]
NumericKnown --> |Yes| NextField
IntegerCheck --> |No| NumericKnown
NextField --> Done(["Send JSON payload"])
```

**Diagram sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [App.tsx:480-503](file://dashboard/src/App.tsx#L480-L503)

**Section sources**
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [App.tsx:480-503](file://dashboard/src/App.tsx#L480-L503)

### Dynamic Behavior: CSV Load vs Manual Entry
| Behavior | CSV Loaded | Manual Entry |
| --- | --- | --- |
| Initial values | Filled from CSV row after mapping. | Empty. |
| Value kind | Determined by mapper for fixed kinds; inferred for mixed kinds. | Defaults to `number` unless changed by user. |
| Raw preservation | Enabled while CSV values are loaded. | Disabled. |
| Numeric input mode | Uses text input to preserve original string representation. | Uses number input for numeric fields. |
| Category dropdown | Shows known values filtered by current kind. | Shows known values filtered by current kind. |
| Result and sample info | Cleared when any field changes. | Cleared when any field changes. |

Key interactions:

- When CSV values are loaded, `csvValuesLoaded` becomes true.
- `FeatureField` receives `preserveRawValue=true`, which forces text inputs for numeric fields.
- Changing any field clears the CSV sample context and previous prediction result.
- Switching a mixed field’s type clears its value to avoid submitting incompatible data.

**Section sources**
- [App.tsx:419-441](file://dashboard/src/App.tsx#L419-L441)
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:631-654](file://dashboard/src/App.tsx#L631-L654)
- [App.tsx:713-779](file://dashboard/src/App.tsx#L713-L779)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

### Examples of Valid Input Formats
Valid formats depend on the feature schema:

| Feature Type | Valid Format Examples | Notes |
| --- | --- | --- |
| Integer numeric | `0`, `1`, `24746` | Must be whole numbers. |
| Float numeric | `0`, `-0.000002`, `0.000001` | Fractional values allowed. |
| String category | `"MQTT"`, `"0x00000002"` | Must match a known string category when present. |
| Mixed numeric | `0`, `1`, `24746` | Choose numeric type first. |
| Mixed string | `"MQTT"`, `"0x00000002"` | Choose string type first. |

Examples come from the feature metadata’s `examples` arrays and known categories.

**Section sources**
- [modelMetadata.ts:25-59](file://dashboard/src/modelMetadata.ts#L25-L59)
- [App.tsx:732-732](file://dashboard/src/App.tsx#L732-L732)

### Common Validation Errors and Messages
| Failure | User-Facing Message Pattern | Cause |
| --- | --- | --- |
| Missing feature | `Enter a value for all features. Missing: ...` | One or more of the 33 fields are empty. |
| Unknown feature | `Unknown model feature: ...` | Internal schema mismatch; should not occur with normal UI usage. |
| Non-finite number | `... must be a finite number.` | Value cannot be parsed as a finite number. |
| Fractional integer | `... must be a whole number.` | Integer field received a decimal value. |
| Unknown string category | `... must match one of the saved string categories.` | String value not in known string values. |
| Unknown numeric category | `... must match one of the saved numeric categories.` | Parsed numeric value not in known numeric values. |
| CSV row index | `Enter a row number of 1 or greater.` | Row index is invalid. |
| CSV column mismatch | `Selected row has N values; expected M columns.` | Row length does not match header length. |
| Missing CSV columns | `CSV is missing required model features: ...` | CSV lacks required feature columns. |
| Invalid numeric in CSV | Reported in CSV status as preserved invalid values | Numeric-looking value fails strict numeric validation. |

**Section sources**
- [App.tsx:509-522](file://dashboard/src/App.tsx#L509-L522)
- [App.tsx:480-503](file://dashboard/src/App.tsx#L480-L503)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)
- [App.tsx:614-628](file://dashboard/src/App.tsx#L614-L628)

## Dependency Analysis
The feature input form depends on stable contracts between the UI, feature metadata, and CSV tools.

```mermaid
graph LR
App["App.tsx"] --> Features["features array"]
App --> ClassIds["classIds"]
App --> CsvTools["readCsvSample, mapCsvSample"]
CsvTools --> Features
Features --> Types["JsonScalar, FeatureInputKind"]
```

**Diagram sources**
- [App.tsx:3-5](file://dashboard/src/App.tsx#L3-L5)
- [App.tsx:418-779](file://dashboard/src/App.tsx#L418-L779)
- [csvTools.ts:1-19](file://dashboard/src/csvTools.ts#L1-L19)
- [modelMetadata.ts:1-64](file://dashboard/src/modelMetadata.ts#L1-L64)

Coupling notes:

- The form assumes the feature list order and names remain stable because it requires all 33 features.
- CSV mapping depends on exact header names matching feature names.
- Mixed-type behavior depends on both metadata and CSV mapper agreeing on string vs numeric interpretation.
- Known-category validation depends on `knownValues` being consistent with the frozen model’s vocabulary.

**Section sources**
- [App.tsx:82-82](file://dashboard/src/App.tsx#L82-L82)
- [csvTools.ts:150-158](file://dashboard/src/csvTools.ts#L150-L158)
- [modelMetadata.ts:61-64](file://dashboard/src/modelMetadata.ts#L61-L64)

## Performance Considerations
- CSV reading streams through the file until the requested row, avoiding loading the entire file into memory.
- The form stores values as strings internally, minimizing conversion overhead until submission.
- Group filtering and field rendering run over a small fixed set of 33 features, so performance impact is minimal.
- Preserving raw CSV values avoids unnecessary numeric parsing during editing.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and resolutions:

| Symptom | Likely Cause | Resolution |
| --- | --- | --- |
| Form refuses to submit | Missing required fields | Fill all 33 features. |
| Numeric field shows text input after CSV load | Raw preservation is active | Edit carefully; the value will still be validated as a number at submit time. |
| Mixed field loses value after type change | Type switch clears the value | Re-enter a value compatible with the selected type. |
| CSV load reports invalid numeric values | Original CSV contains malformed numbers | Correct the source CSV or manually fix the field before submission. |
| Submission rejects a string value | Value not in known string categories | Use the dropdown or enter an exact known category. |
| Submission rejects a numeric value | Value not in known numeric categories | Use the dropdown or enter an exact known numeric category. |
| CSV row number error | Row index out of range or invalid | Enter a positive integer within the file’s row count. |
| CSV header error | Empty or duplicate column names | Fix the CSV header so each column has a unique, non-empty name. |

**Section sources**
- [App.tsx:443-478](file://dashboard/src/App.tsx#L443-L478)
- [App.tsx:505-551](file://dashboard/src/App.tsx#L505-L551)
- [csvTools.ts:98-148](file://dashboard/src/csvTools.ts#L98-L148)
- [csvTools.ts:150-199](file://dashboard/src/csvTools.ts#L150-L199)

## Conclusion
The feature input form is a schema-driven interface for entering 33 MQTT-related model features. It organizes fields into TCP, MQTT connection, and MQTT packet groups; supports numeric, string, and mixed-type inputs; enforces required fields, numeric constraints, integer constraints, and known-category restrictions; and integrates CSV row loading with careful raw value preservation. Its design keeps the user experience aligned with the frozen model’s expectations while providing clear feedback for invalid or unsupported inputs.

[No sources needed since this section summarizes without analyzing specific files]