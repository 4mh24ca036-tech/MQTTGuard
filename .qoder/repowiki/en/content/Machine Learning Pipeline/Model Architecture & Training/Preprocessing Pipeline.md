# Preprocessing Pipeline

<cite>
**Referenced Files in This Document**
- [preprocessing.py](file://models/mqtt_rf_source/preprocessing.py)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [model.py](file://backend/model.py)
- [feature_validator.py](file://src/feature_validator.py)
- [representation_probe.py](file://experiments/phase_2c_representation_probe/representation_probe.py)
- [test_batch.py](file://backend/tests/test_batch.py)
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
This document explains the data preprocessing pipeline that converts raw CSV features into the model-ready format consumed by a Random Forest classifier. The pipeline centers on a fixed 33-feature schema, a frozen categorical vocabulary, zero-filling for missing values, and strict type and category validation. It also documents how artifacts are serialized, how version and compatibility checks are performed, and how pandas DataFrame operations integrate with scikit-learn estimators.

The goal is to make the transformation contract clear: raw CSV rows must arrive as a named DataFrame with exactly the expected 33 columns, preserve their original types during extraction, apply documented conversions where applicable, and pass through `FrozenCategoryEncoder` without introducing unseen categories or invalid numeric values.

## Project Structure
The preprocessing logic lives in the model package, while runtime prediction and validation utilities live in the backend and source layers. Experimental diagnostics validate representation compatibility against the frozen encoder.

```mermaid
graph TB
RawCSV["Raw CSV<br/>33 MQTT/TCP features"] --> Reader["pandas.read_csv<br/>low_memory=False"]
Reader --> MissingFill["fillna(0)<br/>Missing value handling"]
MissingFill --> CategoryCast["astype('category')<br/>Per-column categorical storage"]
CategoryCast --> Vocabulary["global_categories()<br/>Global category vocabulary"]
Vocabulary --> Encoder["FrozenCategoryEncoder.transform()<br/>Code mapping"]
Encoder --> Matrix["float32 feature matrix<br/>33 columns"]
Matrix --> RF["RandomForestClassifier.predict()"]
ModelArtifacts["backend.model.ModelArtifacts<br/>features.json + label_mapping.json"] --> Prediction["predict_class()"]
FrozenPipeline["frozen_pipeline.joblib<br/>preprocess -> rf"] --> Prediction
```

**Diagram sources**
- [preprocessing.py:6-16](file://models/mqtt_rf_source/preprocessing.py#L6-L16)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [preprocessing.py:63-78](file://models/mqtt_rf_source/preprocessing.py#L63-L78)
- [train_rf.py:146-178](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L178)
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [model.py:81-117](file://backend/model.py#L81-L117)

**Section sources**
- [preprocessing.py:1-79](file://models/mqtt_rf_source/preprocessing.py#L1-L79)
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [model.py:1-118](file://backend/model.py#L1-L118)

## Core Components
- **33-feature schema**: A fixed ordered list of TCP and MQTT fields defines the contract between raw extraction and the model.
- **FrozenCategoryEncoder**: A scikit-learn-compatible transformer that maps categorical values to integer codes using a saved global vocabulary.
- **global_categories**: Builds the vocabulary from all training frames before splitting, preserving pandas category ordering.
- **FeatureValidator**: Validates incoming DataFrames against the expected schema, missing values, range sanity checks, and unseen categories.
- **ModelArtifacts and predict_class**: Load serialized artifacts, enforce request-level contracts, and route validated rows through the frozen pipeline.
- **Representation probe**: Diagnoses whether raw string representations can be converted into exact members of the saved category lists.

**Section sources**
- [preprocessing.py:6-16](file://models/mqtt_rf_source/preprocessing.py#L6-L16)
- [preprocessing.py:28-78](file://models/mqtt_rf_source/preprocessing.py#L28-L78)
- [feature_validator.py:21-80](file://src/feature_validator.py#L21-L80)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [model.py:21-70](file://backend/model.py#L21-L70)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [representation_probe.py:28-97](file://experiments/phase_2c_representation_probe/representation_probe.py#L28-L97)

## Architecture Overview
The pipeline has two main phases:

1. **Training-time preprocessing**:
   - Read only the 33 required columns.
   - Fill missing values with zero.
   - Convert each column to pandas categorical.
   - Build a global vocabulary across all training files.
   - Encode categories to integer codes stored as float32.
   - Train the Random Forest on the encoded matrix.
   - Serialize the encoder, model, metadata, and a frozen scikit-learn pipeline.

2. **Runtime prediction**:
   - Load `features.json`, `label_mapping.json`, and `frozen_pipeline.joblib`.
   - Validate input feature names, types, finiteness, and completeness.
   - Wrap the row in a pandas DataFrame.
   - Run the frozen pipeline, which applies `FrozenCategoryEncoder` and then the Random Forest.

```mermaid
sequenceDiagram
participant Producer as "Data producer"
participant Validator as "FeatureValidator"
participant Backend as "backend.model.predict_class"
participant Pipeline as "frozen_pipeline.joblib"
participant Encoder as "FrozenCategoryEncoder"
participant RF as "RandomForestClassifier"
Producer->>Validator : DataFrame with 33 features
Validator-->>Producer : ValidationReport
Producer->>Backend : dict[str, Any] feature_values
Backend->>Backend : validate feature names, types, finiteness
Backend->>Pipeline : predict(pd.DataFrame([row]))
Pipeline->>Encoder : transform(DataFrame)
Encoder->>Encoder : fillna(0), pd.Categorical.codes
Encoder-->>Pipeline : float32 array
Pipeline->>RF : predict(encoded_array)
RF-->>Backend : class_id
Backend-->>Producer : (class_name, class_id)
```

**Diagram sources**
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)

## Detailed Component Analysis

### FrozenCategoryEncoder
`FrozenCategoryEncoder` is a stateless transformer that expects a pandas DataFrame containing the full set of 33 feature columns. Its responsibilities are:

- Enforce that the input is a pandas DataFrame.
- Require every expected feature name to be present.
- Handle pandas categorical columns by converting them to object dtype before encoding.
- Replace missing values with zero.
- Map each value to an integer code using the saved category list for that feature.
- Raise an explicit error when an unseen category appears.
- Return a NumPy array of shape `(n_rows, 33)` with `float32` dtype.

```mermaid
flowchart TD
Start(["transform(X)"]) --> CheckType["Is X a pandas DataFrame?"]
CheckType --> |No| TypeError["Raise TypeError"]
CheckType --> |Yes| CheckColumns["Check all 33 feature names exist"]
CheckColumns --> |Missing| ValueError["Raise ValueError"]
CheckColumns --> |OK| LoopFeatures["For each feature column"]
LoopFeatures --> CategoricalCheck{"Column is categorical?"}
CategoricalCheck --> |Yes| ToObject["Convert to object dtype"]
CategoricalCheck --> |No| KeepDtype["Keep current dtype"]
ToObject --> FillNA["fillna(0)"]
KeepDtype --> FillNA
FillNA --> Encode["pd.Categorical(values, categories[name]).codes"]
Encode --> UnseenCheck{"Any unseen category?"}
UnseenCheck --> |Yes| UnseenError["Raise ValueError with examples"]
UnseenCheck --> |No| WriteCode["Write integer code to result column"]
WriteCode --> NextFeature{"More features?"}
NextFeature --> |Yes| LoopFeatures
NextFeature --> |No| ReturnArray["Return float32 array"]
```

**Diagram sources**
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)

**Section sources**
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)

### Feature Schema and Validation
The 33-feature schema is defined in both the preprocessing module and the validator. The schema includes TCP header and timing fields alongside MQTT flags, message identifiers, protocol metadata, payload-related fields, and will-message fields.

Validation occurs at multiple levels:

| Layer | Responsibility | Key Checks |
|---|---|---|
| Training loader | Raw CSV schema | Exactly 60 raw columns with the 33 features present; deterministic type inference via `low_memory=False`; no remaining NaN after zero-filling. |
| FeatureValidator | DataFrame contract | Exact column count, missing columns, unexpected columns, column order, empty rows, missing-value counts, basic numeric ranges, unseen categories. |
| Runtime predictor | Request contract | Required feature names, allowed Python types, finite floats, ignored extra fields, single-row DataFrame wrapping. |
| Representation probe | Compatibility diagnosis | Whether raw strings can become exact members of saved categories under hex, numeric, and boolean conversion rules. |

```mermaid
classDiagram
class FeatureValidator {
+EXPECTED_FEATURES : list[str]
+categories : dict
+validate(df, input_file) ValidationReport
-_load_categories() void
-_validate_columns(df, report) void
-_validate_values(df, report) void
-_validate_categories(df, report) void
}
class FrozenCategoryEncoder {
+categories : dict
+fit(X, y) FrozenCategoryEncoder
+transform(X) ndarray
}
class ModelArtifacts {
+pipeline
+features : list[str]
+label_mapping : dict
}
class ValidationReport {
+input_file : str
+total_records : int
+valid_records : int
+incompatible_records : int
+missing_value_stats : dict
+unseen_category_stats : dict
+column_errors : list
+value_errors : list
+warnings : list
+is_compatible : bool
}
FeatureValidator --> ValidationReport : "produces"
ModelArtifacts --> FrozenCategoryEncoder : "uses via pipeline"
```

**Diagram sources**
- [feature_validator.py:21-80](file://src/feature_validator.py#L21-L80)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:28-60](file://models/mqtt_rf_source/preprocessing.py#L28-L60)
- [model.py:21-70](file://backend/model.py#L21-L70)

**Section sources**
- [preprocessing.py:6-16](file://models/mqtt_rf_source/preprocessing.py#L6-L16)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)

### Category Encoding Process
During training, each feature column is cast to a pandas categorical type. The global vocabulary is built by concatenating per-file category lists and deduplicating them. This preserves the same ordering used by pandas when columns are concatenated and cast to categorical.

At runtime, `FrozenCategoryEncoder` does not refit. It uses the saved vocabulary directly. If any value is not present in the vocabulary, it fails explicitly rather than silently assigning a default code.

```mermaid
flowchart TD
Frames["List of training DataFrames"] --> ConcatCategories["Concatenate per-file categories<br/>drop_duplicates"]
ConcatCategories --> GlobalVocab["global_categories()<br/>feature -> category list"]
GlobalVocab --> EncoderInit["FrozenCategoryEncoder(categories)"]
EncoderInit --> Transform["transform(DataFrame)"]
Transform --> Codes["Integer codes per feature"]
Codes --> FloatMatrix["float32 matrix"]
```

**Diagram sources**
- [preprocessing.py:63-78](file://models/mqtt_rf_source/preprocessing.py#L63-L78)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)
- [train_rf.py:165-178](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L165-L178)

**Section sources**
- [preprocessing.py:63-78](file://models/mqtt_rf_source/preprocessing.py#L63-L78)
- [train_rf.py:146-178](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L178)

### Missing Value Handling with Zero-Filling
Missing values are handled early in the training pipeline:

1. Only the 33 features are read.
2. `fillna(0)` replaces NaN values.
3. After filling, the loader raises an error if any missing values remain.
4. During `FrozenCategoryEncoder.transform`, missing values are again filled with zero before categorical encoding.

This means missing values are represented as the zero category for each feature. For categorical features, zero may correspond to a specific saved category; for numeric-like features, zero is the intended placeholder.

```mermaid
flowchart TD
RawDataFrame["DataFrame with possible NaN"] --> FillZero["fillna(0)"]
FillZero --> CheckNaN{"Any NaN remains?"}
CheckNaN --> |Yes| TrainingError["Raise ValueError during training"]
CheckNaN --> |No| CastCategory["astype('category')"]
CastCategory --> Encode["FrozenCategoryEncoder.transform"]
Encode --> FillZeroAgain["fillna(0) inside encoder"]
FillZeroAgain --> Code["pd.Categorical.codes"]
```

**Diagram sources**
- [train_rf.py:146-150](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L150)
- [preprocessing.py:50-55](file://models/mqtt_rf_source/preprocessing.py#L50-L55)

**Section sources**
- [train_rf.py:146-150](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L150)
- [preprocessing.py:50-55](file://models/mqtt_rf_source/preprocessing.py#L50-L55)

### Data Type Preservation During Transformation
The training loader records the dtype of each feature before converting to categorical. This manifest is important because some features are numeric text, hexadecimal text, Boolean text, or mixed payloads.

Key points:

- Raw CSV reading uses `low_memory=False` for stable type inference.
- Each column is converted to categorical after zero-filling.
- The final encoded matrix is always `float32`, but this is an internal representation; the semantic meaning depends on the saved category list.
- The representation probe validates whether raw string values can be converted into exact saved categories without guessing.
- The runtime predictor accepts Python scalars of type string, integer, float, boolean, or null, and rejects non-finite floats.

```mermaid
flowchart TD
CSVRead["pd.read_csv(low_memory=False)"] --> RecordDtypes["Record dtypes_before_category_encoding"]
RecordDtypes --> FillZero["fillna(0)"]
FillZero --> CatCast["astype('category')"]
CatCast --> Manifest["dataset_manifest.json"]
Manifest --> Probe["representation_probe.py<br/>dtype-aware conversion checks"]
Probe --> Compatibility["Exact category membership"]
```

**Diagram sources**
- [train_rf.py:146-160](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L160)
- [representation_probe.py:237-279](file://experiments/phase_2c_representation_probe/representation_probe.py#L237-L279)
- [representation_probe.py:140-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L140-L234)

**Section sources**
- [train_rf.py:146-160](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L160)
- [representation_probe.py:28-97](file://experiments/phase_2c_representation_probe/representation_probe.py#L28-L97)
- [representation_probe.py:140-234](file://experiments/phase_2c_representation_probe/representation_probe.py#L140-L234)
- [model.py:87-94](file://backend/model.py#L87-L94)

### Integration with pandas DataFrame Operations
The entire preprocessing pipeline is tightly coupled to pandas:

- Column selection uses `usecols=FEATURES`.
- Missing values use `fillna(0)`.
- Categorical storage uses `astype('category')`.
- Category vocabulary construction uses `pd.concat` over per-file `.cat.categories`.
- Encoding uses `pd.Categorical(...).codes`.
- Runtime prediction wraps a dictionary row in `pd.DataFrame([row])`.

```mermaid
sequenceDiagram
participant Loader as "train_rf.py"
participant Pandas as "pandas"
participant Encoder as "FrozenCategoryEncoder"
participant Predictor as "backend.model"
Loader->>Pandas : read_csv(usecols=FEATURES, low_memory=False)
Loader->>Pandas : fillna(0)
Loader->>Pandas : astype('category')
Loader->>Pandas : concat per-file .cat.categories
Encoder->>Pandas : Categorical(values, categories).codes
Predictor->>Pandas : DataFrame([row])
```

**Diagram sources**
- [train_rf.py:146-178](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L178)
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)
- [preprocessing.py:63-78](file://models/mqtt_rf_source/preprocessing.py#L63-L78)
- [model.py:99-101](file://backend/model.py#L99-L101)

**Section sources**
- [train_rf.py:146-178](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L178)
- [preprocessing.py:43-78](file://models/mqtt_rf_source/preprocessing.py#L43-L78)
- [model.py:99-101](file://backend/model.py#L99-L101)

### Preprocessing Artifact Serialization and Version Compatibility
The training script serializes several artifacts:

| Artifact | Purpose |
|---|---|
| `preprocessing.joblib` | Saved dictionary containing the global category vocabulary, feature list, classes, seed, and missing-fill value. |
| `random_forest.joblib` | Trained Random Forest estimator. |
| `frozen_pipeline.joblib` | Scikit-learn pipeline combining `FrozenCategoryEncoder` and the Random Forest. |
| `features.json` | Ordered list of 33 feature names. |
| `label_mapping.json` | Mapping from class names to integer IDs. |
| `run_config.json` | Configuration including seeds, split settings, versions, and preprocessing caveats. |
| `dataset_manifest.json` | Source file provenance, row counts, offsets, sizes, modification times, hashes, and pre-categorical dtypes. |

Version and compatibility checks include:

- Validating `features.json` contains unique, non-empty feature names.
- Validating `label_mapping.json` maps class names to integers.
- Verifying the loaded pipeline exposes a callable `predict` method.
- Checking that `preprocessing.joblib` contains a `categories` dictionary with the expected features.
- Comparing categories between `preprocessing.joblib` and `frozen_pipeline.joblib`.
- Re-running a sample prediction through the reloaded pipeline to confirm serialization integrity.

```mermaid
flowchart TD
Train["train_rf.py"] --> SavePreprocessing["Save preprocessing.joblib"]
Train --> SaveRF["Save random_forest.joblib"]
Train --> SavePipeline["Save frozen_pipeline.joblib"]
Train --> SaveMetadata["Save features.json + label_mapping.json"]
Train --> SaveConfig["Save run_config.json + dataset_manifest.json"]
Runtime["backend.model.load_artifacts"] --> LoadMeta["Load features.json + label_mapping.json"]
Runtime --> LoadPipeline["Load frozen_pipeline.joblib"]
Probe["representation_probe.py"] --> CompareCategories["Compare preprocessing.joblib vs frozen_pipeline.joblib categories"]
```

**Diagram sources**
- [train_rf.py:196-256](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L196-L256)
- [model.py:46-70](file://backend/model.py#L46-L70)
- [feature_validator.py:106-142](file://src/feature_validator.py#L106-L142)
- [representation_probe.py:261-271](file://experiments/phase_2c_representation_probe/representation_probe.py#L261-L271)

**Section sources**
- [train_rf.py:196-256](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L196-L256)
- [model.py:34-70](file://backend/model.py#L34-L70)
- [feature_validator.py:106-142](file://src/feature_validator.py#L106-L142)
- [representation_probe.py:261-271](file://experiments/phase_2c_representation_probe/representation_probe.py#L261-L271)

### Relationship Between Preprocessing Steps and Final Random Forest Input Requirements
The Random Forest receives a two-dimensional NumPy array of shape `(n_samples, 33)` with `float32` dtype. Each column corresponds to one feature in the fixed order. There is no scaling, no feature selection, and no balancing applied by the preprocessing step.

The frozen pipeline encapsulates this contract:

1. Accept a pandas DataFrame with named features.
2. Apply `FrozenCategoryEncoder`.
3. Pass the resulting float32 array to the Random Forest.
4. Return integer class IDs.

```mermaid
flowchart TD
DataFrame["pandas DataFrame<br/>named 33 features"] --> EncoderStep["preprocess step"]
EncoderStep --> Array["numpy float32 array<br/>shape (n, 33)"]
Array --> RFStep["rf step"]
RFStep --> ClassID["integer class ID"]
```

**Diagram sources**
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:99-117](file://backend/model.py#L99-L117)

**Section sources**
- [preprocessing.py:43-60](file://models/mqtt_rf_source/preprocessing.py#L43-L60)
- [train_rf.py:244-252](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L244-L252)
- [model.py:99-117](file://backend/model.py#L99-L117)

## Dependency Analysis
The preprocessing system has clear boundaries:

- `preprocessing.py` defines the feature schema, frozen encoder, and vocabulary builder.
- `train_rf.py` orchestrates training, artifact serialization, and reproducibility metadata.
- `backend/model.py` loads artifacts and enforces runtime prediction contracts.
- `src/feature_validator.py` provides offline validation of extracted DataFrames.
- `experiments/phase_2c_representation_probe/representation_probe.py` diagnoses representation compatibility without calling the prediction API.
- `backend/tests/test_batch.py` verifies that batch analysis and single-row predictions agree on real samples.

```mermaid
graph LR
Preprocessing["preprocessing.py"] --> Training["train_rf.py"]
Training --> Artifacts["Serialized artifacts"]
Artifacts --> Backend["backend/model.py"]
Artifacts --> Validator["src/feature_validator.py"]
Artifacts --> Probe["experiments/phase_2c_representation_probe/representation_probe.py"]
Backend --> Tests["backend/tests/test_batch.py"]
```

**Diagram sources**
- [preprocessing.py:1-79](file://models/mqtt_rf_source/preprocessing.py#L1-L79)
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [model.py:1-118](file://backend/model.py#L1-L118)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)
- [representation_probe.py:1-720](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L720)
- [test_batch.py:199-234](file://backend/tests/test_batch.py#L199-L234)

**Section sources**
- [preprocessing.py:1-79](file://models/mqtt_rf_source/preprocessing.py#L1-L79)
- [train_rf.py:105-288](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L105-L288)
- [model.py:1-118](file://backend/model.py#L1-L118)
- [feature_validator.py:1-436](file://src/feature_validator.py#L1-L436)
- [representation_probe.py:1-720](file://experiments/phase_2c_representation_probe/representation_probe.py#L1-L720)
- [test_batch.py:199-234](file://backend/tests/test_batch.py#L199-L234)

## Performance Considerations
- **Memory-efficient categorical storage**: Converting columns to pandas categorical reduces memory usage before encoding.
- **Disk-backed training matrix**: The training script writes encoded features to a memory-mapped temporary file to reduce peak RAM.
- **Deterministic type inference**: `low_memory=False` avoids ambiguous pandas type inference across large CSVs.
- **No scaling or feature selection**: The Random Forest receives raw encoded codes, keeping preprocessing fast but making category vocabulary correctness critical.
- **Sample-based serialization check**: A small sample is used to verify that the frozen pipeline serializes and reloads correctly.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Preprocessing Failures and Resolutions

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `TypeError: Pass a pandas DataFrame with named MQTTset features.` | Input to `FrozenCategoryEncoder.transform` is not a pandas DataFrame. | Wrap the input in a pandas DataFrame with the correct feature names. |
| `ValueError: Missing features: [...]` | The DataFrame lacks one or more of the 33 required columns. | Ensure the extractor outputs exactly the expected 33 columns in the correct order. |
| `ValueError: Unseen category in <feature>: [...]` | A value is not present in the saved category vocabulary. | Verify raw representation matches saved categories; apply documented hex, numeric, or boolean conversions where appropriate. |
| `ValueError: Missing values remain in <file>` | NaN values were not replaced with zero before categorical encoding. | Apply `fillna(0)` before casting to categorical. |
| `InvalidFeaturesError: Missing required features` | Runtime prediction received fewer than the required feature names. | Filter or reorder the input dictionary to match `artifacts.features`. |
| `InvalidFeaturesError: Feature ... must be finite` | A float value is NaN or infinity. | Replace non-finite floats with valid values or nulls that the pipeline can handle. |
| `ValueError: features.json must contain unique, non-empty feature names` | Corrupted or incompatible metadata artifact. | Regenerate artifacts from the training pipeline or restore a known-good model directory. |
| `ValueError: preprocessing.joblib must contain a 'categories' dictionary` | Validator cannot load category vocabularies. | Confirm `preprocessing.joblib` exists and contains the expected structure. |
| `ValueError: Saved artifacts disagree on categories for <feature>` | Categories differ between `preprocessing.joblib` and `frozen_pipeline.joblib`. | Rebuild artifacts together so the encoder and pipeline share identical vocabulary. |
| Batch summary disagrees with single-row prediction | Blank CSV cells became NaN instead of null or vice versa. | Normalize blank cells to null before passing to `predict_class`, as shown in the batch test. |

**Section sources**
- [preprocessing.py:43-59](file://models/mqtt_rf_source/preprocessing.py#L43-L59)
- [train_rf.py:146-150](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L150)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [feature_validator.py:106-142](file://src/feature_validator.py#L106-L142)
- [representation_probe.py:261-271](file://experiments/phase_2c_representation_probe/representation_probe.py#L261-L271)
- [test_batch.py:206-228](file://backend/tests/test_batch.py#L206-L228)

### Data Integrity Checks Before Prediction
Use the following checklist before submitting data to the model:

1. Confirm the DataFrame has exactly 33 columns.
2. Confirm column names match the expected schema.
3. Confirm column order matches the expected order.
4. Confirm missing values are handled according to the pipeline contract.
5. Confirm categorical values are members of the saved vocabulary.
6. Confirm numeric values are finite.
7. Confirm the input dictionary passed to `predict_class` contains only the required feature names.
8. If using batch processing, ensure blank CSV cells map to null consistently with the prediction contract.

**Section sources**
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [model.py:81-117](file://backend/model.py#L81-L117)
- [test_batch.py:206-228](file://backend/tests/test_batch.py#L206-L228)

## Conclusion
The preprocessing pipeline is intentionally narrow and deterministic. It transforms raw CSV features into a fixed 33-column categorical encoding, fills missing values with zero, and rejects unseen categories. The frozen pipeline encapsulates this behavior so that production prediction does not require refitting or complex preprocessing logic.

For reliable operation, extractors must preserve the exact schema, represent values in forms accepted by the saved category vocabulary, and respect the missing-value and type contracts enforced by both the validator and the runtime predictor. When incompatibilities arise, the feature validator and representation probe provide structured diagnostics to identify whether the issue is structural, representational, or vocabulary-related.