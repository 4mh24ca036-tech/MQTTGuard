# TCP Layer Features

<cite>
**Referenced Files in This Document**
- [feature_design.json](file://feature_design.json)
- [modelMetadata.ts](file://dashboard/src/modelMetadata.ts)
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
- [phase_2d_investigation.py](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py)
- [PHASE_2D_INVESTIGATION_REPORT.md](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md)
- [generate_fix01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py)
- [validate_fix_01.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py)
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
This document specifies the TCP layer features used by MQTTGuard’s feature vector schema: `tcp.flags`, `tcp.time_delta`, and `tcp.len`. It explains how these fields are represented, validated, extracted from PCAP files with TShark, and interpreted for distinguishing legitimate MQTT traffic from attacks such as floods, slow clients, or malformed packets.

The three TCP features form the transport-layer foundation of the 33-feature model. They are exported as raw strings from TShark and later processed by the preprocessing pipeline. The design also proposes normalized representations for future models while preserving compatibility with the existing baseline.

## Project Structure
MQTTGuard extracts features from PCAP/PCAPNG files using TShark, writes CSV output compatible with the historical MQTTset preprocessing pipeline, and validates those outputs against saved category vocabularies. The dashboard metadata documents the expected input kinds, numeric kinds, cardinality, and examples for each feature.

```mermaid
graph TB
PCAP["PCAP / PCAPNG File"] --> TShark["TShark Field Extraction"]
TShark --> CSV["Extracted Feature CSV"]
CSV --> Extractor["FeatureExtractor<br/>src/feature_extractor.py"]
CSV --> Validator["FeatureValidator<br/>src/feature_validator.py"]
Dashboard["Dashboard Metadata<br/>dashboard/src/modelMetadata.ts"] --> Schema["Feature Vector Schema"]
Design["Feature Design<br/>feature_design.json"] --> Schema
Extractor --> Schema
Validator --> Schema
```

**Diagram sources**
- [feature_extractor.py:33-77](file://src/feature_extractor.py#L33-L77)
- [feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [modelMetadata.ts:13-28](file://dashboard/src/modelMetadata.ts#L13-L28)
- [feature_design.json:19-52](file://feature_design.json#L19-L52)

**Section sources**
- [feature_extractor.py:1-77](file://src/feature_extractor.py#L1-L77)
- [feature_validator.py:1-80](file://src/feature_validator.py#L1-L80)
- [modelMetadata.ts:1-28](file://dashboard/src/modelMetadata.ts#L1-L28)
- [feature_design.json:1-52](file://feature_design.json#L1-L52)

## Core Components
The TCP layer is represented by three core features:

| Feature | Input kind | Numeric kind | Observed cardinality | Meaning |
|---|---|---|---:|---|
| `tcp.flags` | `string` | Not applicable | 8 observed categories | Hexadecimal TCP control-flag mask exported by TShark. |
| `tcp.time_delta` | `number` | `number` | 23,393 observed categories | Floating-point seconds representing time delta between frames in a TCP stream. |
| `tcp.len` | `number` | `integer` | 773 observed categories | Integer TCP payload length in bytes. |

Key schema concepts:

- **`FeatureInputKind`**: The dashboard type defines three input kinds: `number`, `string`, and `mixed`. For TCP features, `tcp.flags` uses `string`, while `tcp.time_delta` and `tcp.len` use `number`.
- **`numericKind`**: When `inputKind` is `number`, `numericKind` distinguishes `integer` from general floating-point `number`. `tcp.len` is an integer; `tcp.time_delta` is a continuous number.
- **`categoryCount`**: Indicates the number of distinct values observed in the saved vocabulary. A high count means exact-category matching is brittle; low counts may represent small protocol codes or flags.
- **Validation rules**: The validator checks column presence, order, empty rows, missing-value statistics, sanity ranges for selected numeric fields, and unseen categories when model vocabularies are available.

**Section sources**
- [modelMetadata.ts:1-28](file://dashboard/src/modelMetadata.ts#L1-L28)
- [feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)
- [feature_design.json:19-52](file://feature_design.json#L19-L52)

## Architecture Overview
The extraction and validation flow for TCP features is:

```mermaid
sequenceDiagram
participant User as "User"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant CSV as "Feature CSV"
participant Validator as "FeatureValidator"
participant Model as "Baseline Model"
User->>Extractor : "extract_from_pcap(pcap_path, output_csv)"
Extractor->>TShark : "Run field extraction for tcp.flags, tcp.time_delta, tcp.len"
TShark-->>Extractor : "Tabular field output"
Extractor->>CSV : "Write CSV with 33 columns"
User->>Validator : "validate(df)"
Validator->>CSV : "Read DataFrame"
Validator->>Validator : "Check columns, missing values, ranges, categories"
Validator-->>User : "ValidationReport"
Note over Validator,Model : "Compatibility depends on frozen categories and preprocessing."
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

**Section sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)

## Detailed Component Analysis

### tcp.flags
`tcp.flags` is the hexadecimal representation of the TCP control-flag mask. In the current schema it is treated as a string category rather than a parsed bit vector.

#### Specification
- **Field name**: `tcp.flags`
- **Input kind**: `string`
- **Numeric kind**: Not applicable
- **Observed category count**: 8
- **Representative values**: Hex strings such as `0x00000002`, `0x00000004`, `0x00000010`, `0x00000011`, `0x00000012`, `0x00000014`, `0x00000018`, `0x00000019`.
- **Packet applicability**: TCP records; absent if the TCP layer or dissector cannot extract the field.
- **Missing value handling**: Missing must be distinct from an all-zero mask unless packet evidence establishes that meaning.

#### Validation Rules
- Accept only non-empty strings when present.
- Treat different hex spellings as potentially equivalent after normalization, but preserve original spelling for compatibility until normalization is implemented.
- Do not infer flag bits without validating the mask against TShark/protocol definitions.
- Separate invalid, missing, and decode-unavailable states.

#### Concrete Examples
- A SYN-only connection request can appear as `0x00000002`.
- A SYN-ACK response can appear as `0x00000012`.
- An ACK-only control frame can appear as `0x00000010`.
- A data-carrying frame often combines PSH and ACK, for example `0x00000018`.

These examples come from deterministic PCAP fixtures that construct TCP headers with explicit flag bytes and verify expected payloads.

#### Role in Distinguishing Traffic
- Legitimate MQTT connections typically include TCP handshake patterns (SYN, SYN-ACK, ACK).
- Floods and denial-of-service attacks may show unusual flag combinations, repeated SYN-like behavior, or malformed TCP segments.
- Malformed traffic may have unexpected flag combinations or inconsistent lengths.

#### Future Representation
The design recommends normalizing `tcp.flags` into a validated integer mask plus documented Boolean flag bits. This reduces brittle exact-string categories and allows unseen combinations to be modeled more robustly.

```mermaid
flowchart TD
Start(["TCP Record"]) --> HasTCP{"TCP layer present?"}
HasTCP --> |No| Missing["Set tcp.flags to unavailable"]
HasTCP --> |Yes| Extract["Extract TShark tcp.flags"]
Extract --> ValidString{"Non-empty string?"}
ValidString --> |No| Missing
ValidString --> |Yes| Normalize["Normalize to integer mask"]
Normalize --> ParseBits["Parse documented TCP flag bits"]
ParseBits --> Emit["Emit mask + Boolean flag indicators"]
Missing --> Emit
```

**Diagram sources**
- [feature_design.json:20-30](file://feature_design.json#L20-L30)
- [generate_fix01.py:725-744](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py#L725-L744)
- [validate_fix_01.py:135-150](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L135-L150)

**Section sources**
- [modelMetadata.ts:26-26](file://dashboard/src/modelMetadata.ts#L26-L26)
- [feature_design.json:20-30](file://feature_design.json#L20-L30)
- [generate_fix01.py:725-744](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_fix01.py#L725-L744)
- [validate_fix_01.py:135-150](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/validate_fix_01.py#L135-L150)

### tcp.time_delta
`tcp.time_delta` is a floating-point number of seconds representing the time difference between frames in the same TCP stream.

#### Specification
- **Field name**: `tcp.time_delta`
- **Input kind**: `number`
- **Numeric kind**: `number`
- **Observed category count**: 23,393
- **Representative values**: Small positive and negative values such as `-0.000002`, `0`, `0.000001`, `0.000002`.
- **Packet applicability**: TCP stream frames; calculation requires the prior frame in the same stream.
- **Missing value handling**: Preserve a distinct missing/unavailable state. Do not convert an absent delta to zero without confirming semantics.

#### Meaning and Semantics
TShark defines `tcp.time_delta` as the time delta from the previous frame in the same TCP stream. It is not simply the difference between the current row and the previous row after applying a display filter. Display filters change emitted rows but do not redefine what “previous frame in this TCP stream” means.

#### Validation Rules
- Accept finite floating-point values when present.
- Allow negative values because they indicate capture-time ordering effects within a stream.
- Do not round, truncate, or quantize values unless explicitly justified by a reproducible exporter configuration.
- Keep missingness separate from valid zero.
- Use causal per-stream window summaries only with prior packets; never use future packets.

#### Time Delta Calculation Between Packets
A safe conceptual calculation is:

```mermaid
flowchart TD
Start(["Frame N in TCP Stream"]) --> Previous["Locate Previous Frame in Same Stream"]
Previous --> Found{"Previous Frame Found?"}
Found --> |No| Unavailable["Set tcp.time_delta to unavailable"]
Found --> |Yes| Timestamps["Get Capture Timestamps"]
Timestamps --> Delta["Compute Current - Previous"]
Delta --> Finite{"Finite Value?"}
Finite --> |No| Invalid["Mark invalid/non-finite"]
Finite --> |Yes| Emit["Emit floating-point seconds"]
```

**Diagram sources**
- [phase_2d_investigation.py:1009-1040](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1009-L1040)
- [PHASE_2D_INVESTIGATION_REPORT.md:43-51](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L43-L51)
- [feature_design.json:32-41](file://feature_design.json#L32-L41)

#### Role in Distinguishing Traffic
- Normal MQTT sessions often show small inter-frame deltas during handshakes and message exchanges.
- Flood attacks may produce bursts of very small or unusually regular deltas.
- Slow client attacks may show long gaps between requests.
- Because the field is stream-relative, its distribution depends on capture timestamps, packet order, dropped packets, reassembled traffic, and TShark version/precision settings.

#### Future Representation
The design proposes retaining the unrounded raw seconds, evaluating a train-fitted signed transform, and computing causal per-stream timing statistics such as median, spread, and rate over a documented prior-packet window.

**Section sources**
- [modelMetadata.ts:27-27](file://dashboard/src/modelMetadata.ts#L27-L27)
- [feature_design.json:32-41](file://feature_design.json#L32-L41)
- [phase_2d_investigation.py:1009-1040](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1009-L1040)
- [PHASE_2D_INVESTIGATION_REPORT.md:43-51](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L43-L51)

### tcp.len
`tcp.len` is the TCP payload length in bytes.

#### Specification
- **Field name**: `tcp.len`
- **Input kind**: `number`
- **Numeric kind**: `integer`
- **Observed category count**: 773
- **Representative values**: Non-negative integers such as `0`, `1`, `2`, `3`.
- **Packet applicability**: TCP records.
- **Missing value handling**: A valid zero length is distinct from missing or unavailable; encode missingness separately.

#### Validation Rules
- Accept non-negative integers when present.
- The validator includes a sanity range check for `tcp.len` from `0` to `65535`.
- Do not confuse `tcp.len` with MQTT remaining length or application payload length.
- Zero-length TCP payload is valid and should not be treated as missing.

#### Length Constraints
- Minimum: `0` bytes.
- Maximum sanity bound used by the validator: `65535` bytes.
- Actual TCP segment size can exceed this bound at higher layers due to IP/TCP header sizes and segmentation, but the validator treats values outside `[0, 65535]` as warnings.

```mermaid
flowchart TD
Start(["TCP Record"]) --> HasLen{"tcp.len present?"}
HasLen --> |No| Missing["Set tcp.len to unavailable"]
HasLen --> |Yes| ParseInt["Parse as integer"]
ParseInt --> ValidInt{"Valid non-negative integer?"}
ValidInt --> |No| Invalid["Mark invalid"]
ValidInt --> |Yes| RangeCheck{"Within [0, 65535]?"}
RangeCheck --> |No| Warning["Record out-of-range warning"]
RangeCheck --> |Yes| Emit["Emit integer byte count"]
Missing --> End(["Done"])
Invalid --> End
Warning --> End
Emit --> End
```

**Diagram sources**
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)
- [feature_design.json:43-52](file://feature_design.json#L43-L52)

#### Role in Distinguishing Traffic
- Legitimate MQTT messages usually carry non-zero TCP payload lengths corresponding to MQTT PDUs.
- Control-only TCP frames may have zero payload length.
- Floods may show many small or uniform payload lengths.
- Fragmented or oversized payloads may reveal malformed or attack-oriented behavior.

**Section sources**
- [modelMetadata.ts:28-28](file://dashboard/src/modelMetadata.ts#L28-L28)
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)
- [feature_design.json:43-52](file://feature_design.json#L43-L52)

## Dependency Analysis
The TCP features depend on several components:

```mermaid
graph LR
PCAP["PCAP File"] --> TShark["TShark"]
TShark --> Fields["tcp.flags<br/>tcp.time_delta<br/>tcp.len"]
Fields --> CSV["Feature CSV"]
CSV --> Extractor["FeatureExtractor"]
CSV --> Validator["FeatureValidator"]
Dashboard["Dashboard Metadata"] --> Schema["Schema Interpretation"]
Design["Feature Design"] --> Schema
```

**Diagram sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [modelMetadata.ts:23-28](file://dashboard/src/modelMetadata.ts#L23-L28)
- [feature_design.json:19-52](file://feature_design.json#L19-L52)

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [modelMetadata.ts:23-28](file://dashboard/src/modelMetadata.ts#L23-L28)
- [feature_design.json:19-52](file://feature_design.json#L19-L52)

## Performance Considerations
- `tcp.flags` is currently a string category; parsing it into a normalized mask and Boolean bits adds CPU work but improves generalization.
- `tcp.time_delta` has very high cardinality; modeling it as a continuous number avoids exact-category rejection and supports transforms and window statistics.
- `tcp.len` is already numeric and benefits from integer representation and simple range checks.
- Window-based timing features must be computed causally and fit only on training groups to avoid leakage.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### TShark Extraction Issues
- If TShark is not installed or unreachable, extraction raises a runtime error.
- Unexpected file extensions trigger warnings but may still proceed.
- Empty TShark output produces a warning about no MQTT packets found.
- Column count mismatches raise errors because the extractor expects exactly 33 columns.

**Section sources**
- [feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [feature_extractor.py:190-248](file://src/feature_extractor.py#L190-L248)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)

### Validation Issues
- Completely empty rows are marked incompatible.
- Missing values are counted per column.
- Sanity ranges warn for `tcp.len`, `mqtt.msgtype`, `mqtt.qos`, `mqtt.ver`, and `mqtt.kalive`.
- Unseen categories cause incompatibility when model vocabularies are loaded.

**Section sources**
- [feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)

### tcp.time_delta Reproducibility
- Values may differ across captures due to timestamps, packet order, stream context, dropped packets, reassembly, TShark version, precision settings, and export behavior.
- Exact reproduction requires original PCAPs and extraction settings.
- No rounding or truncation was performed in the investigation.

**Section sources**
- [phase_2d_investigation.py:1009-1040](file://experiments/phase_2d_incompatibility_investigation/phase_2d_investigation.py#L1009-L1040)
- [PHASE_2D_INVESTIGATION_REPORT.md:43-51](file://experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md#L43-L51)

## Conclusion
The TCP layer features `tcp.flags`, `tcp.time_delta`, and `tcp.len` provide essential transport-level context for MQTTGuard’s classification model. Their current schema preserves compatibility with the historical MQTTset pipeline: `tcp.flags` is a hexadecimal string, `tcp.time_delta` is a floating-point stream-relative time, and `tcp.len` is an integer byte count.

For future models, the design recommends normalizing flag masks, treating timing as continuous numeric data with optional signed transforms and causal window statistics, and keeping payload length as a non-negative integer. Validation should distinguish present values, valid zeros, not-applicable cases, applicable-but-missing data, decode failures, and unknown states. These specifications help ensure that legitimate traffic and attacks are distinguished reliably across different data sources and TShark environments.