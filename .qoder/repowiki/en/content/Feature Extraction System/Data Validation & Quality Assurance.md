# Data Validation & Quality Assurance

<cite>
**Referenced Files in This Document**
- [feature_validator.py](file://src/feature_validator.py)
- [feature_extractor.py](file://src/feature_extractor.py)
- [test_feature_validator.py](file://tests/test_feature_validator.py)
- [feature_design.json](file://experiments/phase_3a_feature_design/feature_design.json)
- [MODEL_FEATURE_COMPATIBILITY_REPORT.md](file://MODEL_FEATURE_COMPATIBILITY_REPORT.md)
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
This document explains the data validation pipeline that ensures MQTTGuard’s extracted features are compatible with the trained Random Forest model and its preprocessing pipeline. The validation system enforces a fixed 33-feature schema, checks column presence and order, detects missing values, performs numeric range sanity checks, and validates categorical values against saved model vocabularies. It also provides structured warnings and errors so operators can diagnose data quality issues before prediction or training.

The feature extraction stage produces a DataFrame with exactly 33 TCP/MQTT fields using TShark. The validation stage then verifies that this output matches the contract expected by the existing preprocessing artifacts, including the frozen category encoder used during training.

## Project Structure
The validation pipeline spans two main source modules and supporting tests and design documentation:

- `src/feature_extractor.py`: Extracts the 33 features from PCAP files and performs initial structural validation.
- `src/feature_validator.py`: Validates the resulting DataFrame against the model’s expected schema, value ranges, and category vocabulary.
- `tests/test_feature_validator.py`: Unit tests covering column validation, value validation, unseen categories, report generation, and compatibility logic.
- `experiments/phase_3a_feature_design/feature_design.json`: Documents the semantic meaning, applicability, and missingness states for each feature.
- `MODEL_FEATURE_COMPATIBILITY_REPORT.md`: Explains how the validator was improved to load model artifacts correctly and why strict string representations may be incompatible with the baseline encoder.

```mermaid
graph TB
PCAP["PCAP / PCAPNG Input"] --> FE["FeatureExtractor<br/>TShark-based extraction"]
FE --> CSV["Extracted Feature CSV"]
CSV --> FV["FeatureValidator<br/>Schema, range, and category validation"]
FV --> Report["ValidationReport<br/>Warnings, errors, compatibility flag"]
ModelArtifacts["Model Artifacts<br/>preprocessing.joblib categories"] -.-> FV
```

**Diagram sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:37-105](file://src/feature_validator.py#L37-L105)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

**Section sources**
- [feature_extractor.py:1-113](file://src/feature_extractor.py#L1-L113)
- [feature_validator.py:1-105](file://src/feature_validator.py#L1-L105)

## Core Components
The validation pipeline is centered on two components:

| Component | Responsibility | Key Outputs |
|---|---|---|
| `FeatureExtractor` | Reads PCAP/PCAPNG files, invokes TShark, parses tabular output into a DataFrame with 33 columns, and performs basic column validation. | `ExtractionResult`, CSV file, error/warning lists. |
| `FeatureValidator` | Validates the DataFrame against the expected 33-feature contract, missing-value rules, numeric range sanity checks, and saved category vocabularies. | `ValidationReport`, JSON report, human-readable summary. |

Important implementation details:

- Both components define the same ordered list of 33 features, ensuring consistency between extraction and validation.
- `FeatureValidator` optionally loads saved category vocabularies from `preprocessing.joblib` or a separate categories file. If loading fails but model artifacts were requested, it reports incompatibility rather than silently passing.
- `ValidationReport` separates column errors, value errors, warnings, missing-value statistics, unseen-category statistics, and an overall compatibility flag.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)
- [feature_validator.py:21-43](file://src/feature_validator.py#L21-L43)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [feature_validator.py:82-143](file://src/feature_validator.py#L82-L143)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

## Architecture Overview
The end-to-end flow is:

1. `FeatureExtractor.extract_from_pcap` validates input paths, verifies TShark, builds the TShark command, executes it, and parses the output into a pandas DataFrame.
2. After parsing, the extractor validates column count, missing columns, extra columns, and column ordering.
3. The resulting DataFrame is written to CSV.
4. `FeatureValidator.validate` receives the DataFrame and runs:
   - Column presence and count checks.
   - Missing row and per-column missing value detection.
   - Numeric range sanity checks.
   - Optional unseen-category validation against saved model vocabularies.
5. A `ValidationReport` summarizes results and indicates whether the data is compatible with the trained model.

```mermaid
sequenceDiagram
participant User as "User"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant Validator as "FeatureValidator"
participant Model as "Saved Categories"
User->>Extractor : extract_from_pcap(pcap_path, output_csv_path)
Extractor->>TShark : run extraction command
TShark-->>Extractor : stdout field rows
Extractor->>Extractor : _parse_tshark_output()
Extractor->>Extractor : _validate_columns()
Extractor-->>User : ExtractionResult + CSV
User->>Validator : validate(DataFrame)
Validator->>Validator : _validate_columns()
Validator->>Validator : _validate_values()
Validator->>Model : load categories (optional)
Validator->>Validator : _validate_categories()
Validator-->>User : ValidationReport
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

## Detailed Component Analysis

### Column Count Verification
The pipeline enforces a strict 33-column contract:

- **Extraction side**: `_parse_tshark_output` raises a `ValueError` if the parsed DataFrame does not have exactly 33 columns. `_validate_columns` records errors for wrong column count, missing columns, unexpected columns, and incorrect column order.
- **Validation side**: `_validate_columns` first checks for missing columns, then checks column count, then warns about unexpected columns, and finally warns if column order differs from the expected order.

This separation is important: extraction fails fast when TShark returns malformed output, while validation provides richer diagnostics for downstream consumers.

```mermaid
flowchart TD
Start(["DataFrame Received"]) --> CheckMissing["Check Missing Columns"]
CheckMissing --> MissingFound{"Missing Columns?"}
MissingFound --> |Yes| ColumnError["Record Column Error"]
MissingFound --> |No| CheckCount["Check Column Count == 33"]
CheckCount --> WrongCount{"Wrong Count?"}
WrongCount --> |Yes| ColumnError
WrongCount --> |No| CheckExtra["Check Unexpected Columns"]
CheckExtra --> ExtraFound{"Unexpected Columns?"}
ExtraFound --> |Yes| WarningExtra["Record Warning"]
ExtraFound --> |No| CheckOrder["Check Column Order"]
CheckOrder --> OrderWrong{"Order Wrong?"}
OrderWrong --> |Yes| WarningOrder["Record Warning"]
OrderWrong --> |No| PassColumns["Column Schema OK"]
```

**Diagram sources**
- [feature_extractor.py:325-337](file://src/feature_extractor.py#L325-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)
- [feature_validator.py:228-258](file://src/feature_validator.py#L228-L258)

**Section sources**
- [feature_extractor.py:325-337](file://src/feature_extractor.py#L325-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)
- [feature_validator.py:228-258](file://src/feature_validator.py#L228-L258)

### Missing Value Handling
The validator distinguishes several kinds of missingness:

- Completely empty rows are counted as incompatible records.
- Per-column missing counts are recorded in `missing_value_stats`.
- The design documentation defines multiple missingness states such as present, valid zero, not applicable, applicable but missing, could not decode, and unknown. These states guide future representation changes, but the current validator focuses on detecting null-like values and unseen categories.

```mermaid
flowchart TD
RowStart["Row Processing"] --> AllNull["All Values Null or Empty?"]
AllNull --> |Yes| Incompatible["Mark Row Incompatible"]
AllNull --> |No| PerCol["Count Missing Values Per Column"]
PerCol --> Stats["Update missing_value_stats"]
Incompatible --> End(["Row Validity Updated"])
Stats --> End
```

**Diagram sources**
- [feature_validator.py:260-276](file://src/feature_validator.py#L260-L276)
- [feature_design.json:510-540](file://experiments/phase_3a_feature_design/feature_design.json#L510-L540)

**Section sources**
- [feature_validator.py:260-276](file://src/feature_validator.py#L260-L276)
- [feature_design.json:510-540](file://experiments/phase_3a_feature_design/feature_design.json#L510-L540)

### Data Type Consistency Checks
The current validator does not enforce exact pandas dtypes across all 33 columns. Instead, it:

- Keeps TShark output as strings during parsing.
- Uses `pd.to_numeric(..., errors='coerce')` only for specific numeric range checks.
- Relies on saved category vocabularies to detect unseen categorical values.
- Reports type-related incompatibilities through unseen-category errors when values do not match the frozen encoder’s expectations.

The compatibility report notes that strict string representations from CSV reading can differ from the training representation because the baseline encoder fills nulls with zero and uses exact category membership without coercing numeric strings or empty strings.

**Section sources**
- [feature_extractor.py:315-321](file://src/feature_extractor.py#L315-L321)
- [feature_validator.py:287-306](file://src/feature_validator.py#L287-L306)
- [MODEL_FEATURE_COMPATIBILITY_REPORT.md:37-49](file://MODEL_FEATURE_COMPATIBILITY_REPORT.md#L37-L49)
- [MODEL_FEATURE_COMPATIBILITY_REPORT.md:95-100](file://MODEL_FEATURE_COMPATIBILITY_REPORT.md#L95-L100)

### Range Validations
The validator applies explicit numeric range sanity checks to selected fields:

| Field | Expected Range | Purpose |
|---|---:|---|
| `tcp.len` | 0 to 65535 | TCP payload length sanity check. |
| `mqtt.msgtype` | 1 to 15 | MQTT control packet type sanity check. |
| `mqtt.qos` | 0 to 2 | QoS level sanity check. |
| `mqtt.ver` | 3 to 5 | MQTT protocol version sanity check. |
| `mqtt.kalive` | 0 to 65535 | Keep-alive duration sanity check. |

Values outside these ranges generate warnings rather than hard failures. This allows the validator to flag suspicious data without rejecting every record with unusual but potentially valid values.

```mermaid
flowchart TD
Start(["Numeric Range Checks"]) --> Iterate["Iterate Defined Fields"]
Iterate --> Convert["Convert Column to Numeric with Coercion"]
Convert --> OutOfRange{"Value Outside Range?"}
OutOfRange --> |Yes| Warn["Add Warning with Field and Count"]
OutOfRange --> |No| NextField["Next Field"]
Warn --> NextField
NextField --> Done(["Checks Complete"])
```

**Diagram sources**
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)

**Section sources**
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)

### Category Validation Against Saved Model Vocabularies
When model artifacts are available, the validator loads the saved category dictionary and checks each categorical column against the frozen encoder’s behavior:

1. Load `preprocessing.joblib` and extract the `categories` mapping.
2. Verify that all 33 expected features are present in the vocabulary.
3. For each categorical column, convert to object, fill nulls with zero, and use `pd.Categorical(values, categories=...)`.
4. Rows with unseen codes are marked incompatible.
5. Unseen values are collected per column for reporting.

If the validator was configured to use model artifacts but cannot load them, it adds a value error indicating that model compatibility was not verified and marks the dataset as not compatible.

```mermaid
flowchart TD
Start(["Category Validation"]) --> LoadCategories["Load Saved Categories"]
LoadCategories --> Loaded{"Categories Loaded?"}
Loaded --> |No| ReportFailure["Report Vocabulary Load Failure"]
Loaded --> |Yes| IterateCols["Iterate Categorical Columns"]
IterateCols --> Encode["Encode with Frozen Category Rules"]
Encode --> Unseen{"Unseen Values Found?"}
Unseen --> |Yes| MarkIncompatible["Mark Rows Incompatible<br/>Record Unseen Values"]
Unseen --> |No| NextCol["Next Column"]
MarkIncompatible --> NextCol
NextCol --> End(["Compatibility Updated"])
```

**Diagram sources**
- [feature_validator.py:106-143](file://src/feature_validator.py#L106-L143)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

**Section sources**
- [feature_validator.py:106-143](file://src/feature_validator.py#L106-L143)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

### Warning and Error Reporting Mechanisms
The validator separates feedback into three categories:

| Feedback Type | Meaning | Typical Source |
|---|---|---|
| Column errors | Structural schema problems that make the DataFrame incompatible. | Missing columns, wrong column count. |
| Value errors | Problems with values or model compatibility. | Completely empty rows, unseen categories, unavailable model vocabularies. |
| Warnings | Potentially problematic but not automatically fatal conditions. | Unexpected columns, wrong column order, out-of-range numeric values. |

The report includes:

- `column_errors`: List of structural validation failures.
- `value_errors`: List of value-level or model-compatibility failures.
- `warnings`: List of advisory messages.
- `missing_value_stats`: Per-column missing value counts.
- `unseen_category_stats`: Per-column lists of unseen categorical values.
- `is_compatible`: Boolean indicating whether the data passes all required checks.
- `valid_records` and `incompatible_records`: Record-level summaries.

A human-readable summary can be generated via `generate_summary`, and the report can be persisted as JSON via `save_report`.

**Section sources**
- [feature_validator.py:21-34](file://src/feature_validator.py#L21-L34)
- [feature_validator.py:213-227](file://src/feature_validator.py#L213-L227)
- [feature_validator.py:350-435](file://src/feature_validator.py#L350-L435)

### Examples of Valid vs Invalid Feature Vectors
Valid feature vectors should satisfy:

- Exactly 33 columns.
- Columns named exactly as expected.
- No completely empty rows.
- Numeric fields within defined sanity ranges.
- Categorical values present in the saved model vocabulary.

Invalid feature vectors include:

- Fewer or more than 33 columns.
- Missing expected columns.
- Completely empty rows.
- Numeric values outside defined ranges.
- Categorical values not present in the saved vocabulary.
- Data submitted when model vocabularies were requested but could not be loaded.

Unit tests demonstrate these cases by constructing DataFrames with correct columns, missing columns, extra columns, wrong order, empty rows, out-of-range values, and unseen categories.

**Section sources**
- [test_feature_validator.py:80-173](file://tests/test_feature_validator.py#L80-L173)
- [test_feature_validator.py:176-251](file://tests/test_feature_validator.py#L176-L251)
- [test_feature_validator.py:254-342](file://tests/test_feature_validator.py#L254-L342)

### How Validation Failures Are Handled
- Column errors cause early termination of the validation workflow and mark the dataset as incompatible.
- Value errors increment `incompatible_records` and contribute to an overall failure state.
- Warnings do not automatically set `is_compatible` to false unless they reflect a deeper incompatibility, such as unavailable model vocabularies.
- When model vocabularies are unavailable but were requested, the validator explicitly reports that model compatibility was not verified and sets `is_compatible` to false.

**Section sources**
- [feature_validator.py:180-209](file://src/feature_validator.py#L180-L209)
- [feature_validator.py:213-227](file://src/feature_validator.py#L213-L227)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)

## Dependency Analysis
The validation pipeline depends on:

- **pandas**: DataFrame construction, missing-value detection, numeric coercion, and categorical encoding.
- **numpy**: Indexing and boolean masking for incompatible rows.
- **joblib**: Loading the saved `preprocessing.joblib` artifact when model directories are provided.
- **TShark**: External tool invoked by `FeatureExtractor` to parse PCAP/PCAPNG files.
- **Saved model artifacts**: `preprocessing.joblib` containing the frozen category vocabulary used by the original preprocessing pipeline.

```mermaid
graph LR
Pandas["pandas"] --> Validator["FeatureValidator"]
Numpy["numpy"] --> Validator
Joblib["joblib"] --> Validator
TShark["TShark"] --> Extractor["FeatureExtractor"]
Extractor --> Validator
ModelJoblib["preprocessing.joblib"] --> Validator
```

**Diagram sources**
- [feature_validator.py:8-16](file://src/feature_validator.py#L8-L16)
- [feature_validator.py:116-127](file://src/feature_validator.py#L116-L127)
- [feature_extractor.py:8-16](file://src/feature_extractor.py#L8-L16)
- [feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)

**Section sources**
- [feature_validator.py:8-16](file://src/feature_validator.py#L8-L16)
- [feature_validator.py:116-127](file://src/feature_validator.py#L116-L127)
- [feature_extractor.py:8-16](file://src/feature_extractor.py#L8-L16)
- [feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)

## Performance Considerations
For large datasets, the following considerations apply:

- **TShark execution time**: Large PCAP files can take significant time to process. The extractor does not impose a timeout during extraction, which avoids premature termination but may block long-running jobs.
- **Pandas operations**: Missing-value detection, numeric coercion, and categorical encoding operate over the full DataFrame. For very large inputs, memory usage and processing time grow linearly with row count.
- **Category validation cost**: Checking unseen categories requires creating a categorical object per column and comparing against saved vocabularies. This is more expensive than simple schema checks.
- **Early exits**: Column errors cause early returns, avoiding unnecessary value checks when the schema is already invalid.
- **Batching strategy**: For extremely large datasets, consider validating batches of rows and aggregating reports, though the current API validates one DataFrame at a time.

Recommended strategies:

- Validate schema first; only proceed to value and category checks when the column structure is correct.
- Use model artifacts only when model compatibility must be verified; otherwise, skip category loading to reduce overhead.
- Monitor logs for warnings about unexpected columns, wrong column order, and out-of-range values.
- Persist validation reports to track data quality trends across runs.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Validation Errors
| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Missing columns error | TShark did not export all 33 fields or the DataFrame was filtered. | Inspect TShark command and output; ensure no post-processing removes columns. |
| Wrong column count | Extra or dropped columns exist. | Align DataFrame columns with the expected 33-feature list. |
| Column order warning | Columns exist but are reordered. | Reorder columns to match the expected sequence. |
| Completely empty rows | Rows contain only null or empty values. | Remove or repair rows where no packet information was extracted. |
| Out-of-range numeric warning | A numeric field has an unexpected value. | Investigate capture/export differences; update validation ranges only after protocol evidence. |
| Unseen categories error | Categorical value not present in saved vocabulary. | Update model vocabularies or adjust extraction to match training representation. |
| Model vocabularies could not be loaded | `preprocessing.joblib` missing or malformed. | Provide a valid model directory or categories file. |

### Interpreting Compatibility Results
- `is_compatible = True`: The DataFrame passed schema checks, had no incompatible rows, and model vocabularies were successfully loaded.
- `is_compatible = False`: One or more column errors, value errors, incompatible rows, or unavailable model vocabularies were detected.
- `valid_records`: Number of rows considered compatible after excluding incompatible rows.
- `incompatible_records`: Number of rows rejected due to empty rows or unseen categories.

### Debugging Steps
1. Run extraction and inspect the CSV header to confirm 33 columns.
2. Run validation and review the generated summary.
3. Check `column_errors` for schema mismatches.
4. Check `value_errors` for empty rows, unseen categories, or vocabulary load failures.
5. Check `warnings` for unexpected columns, wrong order, or out-of-range values.
6. If model compatibility is required, verify that `preprocessing.joblib` contains a `categories` dictionary with all 33 features.

**Section sources**
- [feature_validator.py:228-258](file://src/feature_validator.py#L228-L258)
- [feature_validator.py:260-306](file://src/feature_validator.py#L260-L306)
- [feature_validator.py:308-348](file://src/feature_validator.py#L308-L348)
- [feature_validator.py:350-435](file://src/feature_validator.py#L350-L435)
- [MODEL_FEATURE_COMPATIBILITY_REPORT.md:101-117](file://MODEL_FEATURE_COMPATIBILITY_REPORT.md#L101-L117)

## Conclusion
MQTTGuard’s data validation pipeline enforces a strict 33-feature contract between TShark-based extraction and the trained Random Forest model. It combines structural checks, missing-value detection, numeric range sanity checks, and frozen-category validation to protect downstream modeling and prediction workflows. The validator’s structured warnings and errors make it possible to identify schema drift, data-quality problems, and representation mismatches early.

For production use, maintain alignment between the extraction configuration, the saved preprocessing artifacts, and the validation rules. When introducing new features or changing representations, update both the semantic design and the validator so that data integrity is preserved throughout the extraction pipeline.

[No sources needed since this section summarizes without analyzing specific files]