# Features Schema (features.json)

<cite>
**Referenced Files in This Document**
- [models/rf_baseline_seed7/20261015_151127/features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [feature_design.json](file://feature_design.json)
- [src/feature_extractor.py](file://src/feature_extractor.py)
- [src/feature_validator.py](file://src/feature_validator.py)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md](file://experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md)
- [FEATURE_REPRESENTATION_COMPARISON.md](file://FEATURE_REPRESENTATION_COMPARISON.md)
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
This document describes the MQTTGuard 33-feature schema defined by `features.json` and used throughout the project to represent TCP and MQTT protocol characteristics for traffic classification. The schema is not a free-form JSON object; it is an ordered list of 33 TShark field names that must be extracted from PCAP files, preserved in exact order, and passed through the baseline preprocessing pipeline before being consumed by the Random Forest model.

The features cover:
- Transport-layer TCP properties such as flags, inter-frame timing, and payload length.
- MQTT control-packet metadata such as message type, header flags, QoS, retain, duplicate, protocol name, version, keep-alive, and connection-related flags.
- Connection acknowledgment fields, subscription request/grant codes, and optional Will topic/payload indicators.
- A high-cardinality application payload column intended for PUBLISH messages.

The repository’s design documentation emphasizes that these are **historical baseline features**, not a fully normalized or privacy-preserving experimental representation. Many fields were originally exported as strings or numeric categories and then encoded with a frozen categorical encoder. Missing values are currently filled with zero before encoding, which means missingness and valid zeros can be conflated in the saved baseline pipeline.

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_design.json:1-18](file://feature_design.json#L1-L18)
- [feature_design.json:19-382](file://feature_design.json#L19-L382)

## Project Structure
The feature schema lives in the saved model directory, while the extraction and validation logic live under `src`. The baseline preprocessing defines the same 33-field order and the category-encoding behavior expected by the trained model.

```mermaid
graph TB
PCAP["PCAP / PCAPNG File"] --> Extractor["FeatureExtractor<br/>TShark field extraction"]
Extractor --> CSV["Extracted CSV<br/>33 columns in fixed order"]
CSV --> Validator["FeatureValidator<br/>Column and value checks"]
CSV --> Preprocessor["FrozenCategoryEncoder<br/>fillna(0) + frozen categories"]
Preprocessor --> Model["Random Forest Classifier"]
Design["feature_design.json<br/>Baseline constraints and semantics"] --> Extractor
Design --> Preprocessor
```

**Diagram sources**
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-35](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L35)
- [feature_design.json:14-18](file://feature_design.json#L14-L18)

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)

## Core Components
The core components involved in defining, extracting, validating, and consuming the 33-feature schema are:

| Component | Responsibility | Key Behavior |
|---|---|---|
| `features.json` | Defines the canonical 33-field schema | Ordered list of TShark field names used by the baseline model |
| `FeatureExtractor` | Reads PCAPs and runs TShark | Builds `-e` arguments for each feature, parses tabular output into a DataFrame, validates column count and order |
| `FeatureValidator` | Checks compatibility with the baseline pipeline | Validates columns, missing values, basic numeric ranges, and unseen categories when vocabularies are available |
| `preprocessing.py` | Frozen preprocessing for the Random Forest | Defines the same 33 features, fills missing values with zero, maps categories using a frozen vocabulary |
| `feature_design.json` | Baseline contract and semantic design | Documents original types, packet applicability, missingness states, risks, and future normalization recommendations |

The extractor treats all TShark output as strings initially and does not perform per-field parsing. Validation performs only lightweight range checks for a few numeric-looking fields. The preprocessing step is stricter: it requires exactly the 33 named columns, converts missing values to zero, and rejects unseen categories.

**Section sources**
- [src/feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [src/feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)
- [src/feature_validator.py:37-80](file://src/feature_validator.py#L37-L80)
- [src/feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [feature_design.json:14-18](file://feature_design.json#L14-L18)

## Architecture Overview
The end-to-end flow from PCAP to model input is:

```mermaid
sequenceDiagram
participant User as "User"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant CSV as "Extracted CSV"
participant Validator as "FeatureValidator"
participant Preprocessor as "FrozenCategoryEncoder"
participant Model as "Random Forest"
User->>Extractor : extract_from_pcap(pcap_path, output_csv_path)
Extractor->>TShark : run with -Y mqtt and -e for each of the 33 features
TShark-->>Extractor : tabular field output
Extractor->>CSV : write DataFrame with 33 columns
User->>Validator : validate(df)
Validator-->>User : report with missing/unseen stats
User->>Preprocessor : transform(features_df)
Preprocessor->>Preprocessor : fillna(0) and map frozen categories
Preprocessor-->>Model : float32 array of 33 encoded features
```

**Diagram sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

## Detailed Component Analysis

### Schema Definition: `features.json`
The schema file contains exactly 33 string entries. Each entry is a TShark field selector. The order matters because the baseline preprocessing and model expect a fixed column sequence.

| Index | Feature | Protocol Layer | Purpose in Classification | Data Type in Saved Baseline | Valid Range / Semantics | Typical Legitimate Pattern | Typical Malicious Pattern |
|---|---|---|---|---|---|---|---|
| 1 | `tcp.flags` | TCP | Captures transport control state such as SYN, ACK, FIN, RST, PSH. Helps distinguish handshake, data transfer, teardown, and malformed TCP behavior. | `object` | Hexadecimal flag mask exported by TShark; bit meaning depends on dissector and capture context. | Normal CONNECT/PUBLISH flows show expected SYN/ACK/PSH sequences. | Flood or malformed attacks may show unusual combinations such as repeated SYN without completion or unexpected RST patterns. |
| 2 | `tcp.time_delta` | TCP | Inter-frame arrival time within a TCP stream. Can indicate burstiness, keep-alive pacing, slowloris-like delays, or flooding bursts. | `float64` | Seconds since previous frame in the same TCP stream. No rounding rule is established in the baseline. | Regular publish/subscribe intervals or periodic keep-alives. | Rapid bursts or very long idle gaps followed by floods. |
| 3 | `tcp.len` | TCP | TCP segment payload length in bytes. Used to detect unusually small or large segments, fragmentation patterns, and payload volume anomalies. | `int64` | Nonnegative byte count. Must not be confused with MQTT Remaining Length. | Small CONNECT/PING packets and larger PUBLISH payloads. | Very small repeated segments during flood or malformed traffic. |
| 4 | `mqtt.conack.flags` | MQTT CONNACK | Flags byte of the connection acknowledgment. Encodes reserved and Session Present bits. | `object` | Unsigned 8-bit hexadecimal mask. | Normal successful or failed connection acknowledgments. | Unexpected flag combinations may indicate malformed or crafted CONNACK responses. |
| 5 | `mqtt.conack.flags.reserved` | MQTT CONNACK | Reserved bit inside CONNACK flags. Should normally be zero in well-behaved clients/servers. | `float64` | Boolean-like indicator. | Zero. | Nonzero reserved bit may indicate malformed or nonstandard behavior. |
| 6 | `mqtt.conack.flags.sp` | MQTT CONNACK | Session Present flag indicating whether the server retained session state. | `float64` | Boolean-like indicator. | True after reconnect with existing session; false for new session. | Repeated reconnections with inconsistent session state may appear anomalous. |
| 7 | `mqtt.conack.val` | MQTT CONNACK | Connection result code. Distinguishes success, authentication failure, unauthorized access, and other outcomes. | `float64` | Finite protocol result code. | Zero or documented success code. | Repeated failure codes may indicate brute-force or misconfiguration. |
| 8 | `mqtt.conflag.cleansess` | MQTT CONNECT | Clean Session flag. Indicates whether the client requests a clean session. | `float64` | Boolean-like indicator. | Often true for ephemeral clients. | May vary across attack campaigns depending on session reuse strategy. |
| 9 | `mqtt.conflag.passwd` | MQTT CONNECT | Password-present indicator. Does not contain password contents. | `float64` | Boolean-like indicator. | Present for authenticated connections. | Brute-force campaigns may repeatedly send CONNECT with passwords. |
| 10 | `mqtt.conflag.qos` | MQTT CONNECT | Will QoS level. Only meaningful when Will is present. | `float64` | Small discrete protocol code. | Zero or documented Will QoS value. | Unusual Will QoS values may indicate malformed CONNECT packets. |
| 11 | `mqtt.conflag.reserved` | MQTT CONNECT | Reserved bit in CONNECT flags. | `float64` | Boolean-like indicator. | Zero. | Nonzero reserved bit may indicate malformed CONNECT. |
| 12 | `mqtt.conflag.retain` | MQTT CONNECT | Will Retain flag. Only meaningful when Will is present. | `float64` | Boolean-like indicator. | Depends on Will configuration. | Inconsistent Will retain settings may appear in crafted traffic. |
| 13 | `mqtt.conflag.uname` | MQTT CONNECT | Username-present indicator. Does not contain username contents. | `float64` | Boolean-like indicator. | Present for authenticated connections. | Brute-force campaigns may repeatedly send usernames. |
| 14 | `mqtt.conflag.willflag` | MQTT CONNECT | Will-present indicator. Controls applicability of Will-related fields. | `float64` | Boolean-like indicator. | False for normal clients without Will. | Some malicious clients may set Will to trigger server-side actions. |
| 15 | `mqtt.conflags` | MQTT CONNECT | CONNECT flags byte. Overlaps with individual CONNECT flag fields. | `object` | Hexadecimal mask. | Standard CONNECT flag combinations. | Unusual masks may indicate malformed or crafted CONNECT packets. |
| 16 | `mqtt.dupflag` | MQTT Control Packet | Duplicate flag. Observed mainly on PUBLISH but with rare exceptions. | `float64` | Boolean-like indicator when applicable. | False for normal first delivery. | Repeated duplicates may indicate retransmission or replay behavior. |
| 17 | `mqtt.hdrflags` | MQTT Fixed Header | MQTT fixed-header flags byte. Meaning depends on message type. | `object` | Hexadecimal mask. | Standard header flags per message type. | Invalid or reserved flag combinations may indicate malformed packets. |
| 18 | `mqtt.kalive` | MQTT CONNECT | Keep-alive interval in seconds. | `float64` | Numeric duration. | Reasonable positive interval. | Zero, extremely large, or highly variable keep-alive values may be anomalous. |
| 19 | `mqtt.len` | MQTT Fixed Header | MQTT Remaining Length. Application-layer length, distinct from `tcp.len`. | `float64` | Nonnegative integer representing remaining length. | Matches expected PDU size for the message type. | Extremely large lengths may indicate buffer overflow attempts or malformed PDUs. |
| 20 | `mqtt.msg` | MQTT Payload | Raw application payload, primarily for PUBLISH. High cardinality. | `object` in payload-bearing sources; `float64` after fill in slowite source. | Variable-length payload bytes represented as exporter-specific strings. | JSON, text topics, or small telemetry payloads. | Large binary blobs, encoded commands, or repeated malicious payloads. |
| 21 | `mqtt.msgid` | MQTT Control Packet | Message identifier used for correlation. Applicable to selected packet types and QoS levels. | `float64` | Protocol identifier; not a continuous measurement. | Sequential or session-local identifiers. | Reused or out-of-order identifiers may indicate replay or malformed behavior. |
| 22 | `mqtt.msgtype` | MQTT Fixed Header | MQTT control-packet type code. Central to feature applicability. | `float64` | Nominal categorical code. | Values 1–14 for standard MQTT control packets. | Unknown or reserved types may indicate malformed or unsupported traffic. |
| 23 | `mqtt.proto_len` | MQTT CONNECT | Protocol-name length in bytes. | `float64` | Numeric length. | Matches length of `"MQTT"` or configured protocol name. | Mismatched or unusual lengths may indicate malformed CONNECT. |
| 24 | `mqtt.protoname` | MQTT CONNECT | Protocol name string. | `object` | Nominal categorical identifier. | `"MQTT"`. | Alternate or malformed protocol names may indicate crafted traffic. |
| 25 | `mqtt.qos` | MQTT Control Packet | Quality of Service level. Primarily observed on PUBLISH. | `float64` | Discrete protocol code. | 0, 1, or 2 depending on policy. | Unusual QoS usage may correlate with specific attack strategies. |
| 26 | `mqtt.retain` | MQTT Control Packet | Retain flag. Primarily observed on PUBLISH. | `float64` | Boolean-like indicator. | True for retained messages. | Excessive retained messages may be part of flooding or state manipulation. |
| 27 | `mqtt.sub.qos` | MQTT SUBSCRIBE | Requested QoS for subscription filters. | `float64` | Discrete protocol code. | Documented requested QoS values. | Out-of-range or inconsistent values may indicate malformed subscriptions. |
| 28 | `mqtt.suback.qos` | MQTT SUBACK | Granted QoS or return code. | `float64` | Categorical outcome code. | Success or documented grant/failure codes. | Repeated failure codes may indicate authorization or subscription abuse. |
| 29 | `mqtt.ver` | MQTT CONNECT | MQTT protocol version. | `float64` | Nominal categorical version code. | 3 or 4/5 depending on implementation. | Unsupported or future versions may require explicit handling. |
| 30 | `mqtt.willmsg` | MQTT CONNECT Will | Will payload. All observed training sources have no non-null values. | `float64` after fill | Not demonstrated in training data. | N/A in observed dataset. | N/A in observed dataset. |
| 31 | `mqtt.willmsg_len` | MQTT CONNECT Will | Will payload length. All observed training sources have no non-null values. | `float64` after fill | Numeric length if supported. | N/A in observed dataset. | N/A in observed dataset. |
| 32 | `mqtt.willtopic` | MQTT CONNECT Will | Will topic. All observed training sources have no non-null values. | `float64` after fill | Topic string if supported. | N/A in observed dataset. | N/A in observed dataset. |
| 33 | `mqtt.willtopic_len` | MQTT CONNECT Will | Will topic length. All observed training sources have no non-null values. | `float64` after fill | Numeric length if supported. | N/A in observed dataset. | N/A in observed dataset. |

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [feature_design.json:19-382](file://feature_design.json#L19-L382)
- [feature_design.json:542-651](file://feature_design.json#L542-L651)
- [FEATURE_REPRESENTATION_COMPARISON.md:165-191](file://FEATURE_REPRESENTATION_COMPARISON.md#L165-L191)

### Extraction Pipeline: How TShark Produces the 33 Features
The extractor builds a TShark command that:
- Reads the input PCAP/PCAPNG file.
- Applies the display filter `mqtt` by default.
- Uses `-T fields` to export structured fields.
- Adds one `-e <field>` argument for each of the 33 features.
- Parses the resulting CSV-like output into a pandas DataFrame.
- Keeps all values as strings initially.
- Renames columns to the expected 33-feature order.

```mermaid
flowchart TD
Start(["extract_from_pcap"]) --> ValidateInput["Validate PCAP path and extension"]
ValidateInput --> VerifyTShark["Verify TShark installation and version"]
VerifyTShark --> BuildCmd["Build TShark command<br/>-r pcap -Y mqtt -T fields -e for each of 33 features"]
BuildCmd --> RunTShark["Run TShark subprocess"]
RunTShark --> ParseOutput["Parse stdout as CSV with dtype=str"]
ParseOutput --> ValidateColumns["Validate 33 columns and order"]
ValidateColumns --> WriteCSV["Write CSV to output path"]
WriteCSV --> Result(["ExtractionResult"])
```

**Diagram sources**
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)

**Section sources**
- [src/feature_extractor.py:79-113](file://src/feature_extractor.py#L79-L113)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_extractor.py:273-337](file://src/feature_extractor.py#L273-L337)

### Preprocessing and ML Input Requirements
The baseline preprocessing expects:
- A pandas DataFrame with exactly the 33 named features.
- Missing values filled with zero before encoding.
- Categorical mapping using a frozen vocabulary.
- Output as a NumPy float32 array for the Random Forest model.

```mermaid
classDiagram
class FrozenCategoryEncoder {
+categories dict
+fit(X, y) FrozenCategoryEncoder
+transform(X) ndarray
}
class RandomForest {
+predict(features) labels
+score(X, y) score
}
FrozenCategoryEncoder --> RandomForest : "feeds encoded features"
```

**Diagram sources**
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

Key implications:
- Missing values are converted to zero.
- Unseen categories raise an error rather than being mapped to a safe unknown bucket.
- No scaling or feature selection is performed by the baseline preprocessing.
- The model consumes encoded integer indices, not raw protocol values.

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-35](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L35)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L79)
- [feature_design.json:14-18](file://feature_design.json#L14-L18)

### Missing Value Handling and Normalization Strategy
The current baseline uses a simple missing-value strategy:
- Missing values are filled with zero.
- Categorical fields are encoded using a frozen vocabulary.
- There is no separate missingness indicator in the baseline pipeline.
- Normalization is not applied by the baseline preprocessing.

The design documentation recommends a richer missingness model:
- `present`
- `valid_zero`
- `not_applicable`
- `applicable_but_missing`
- `could_not_decode`
- `unknown`

It also recommends:
- Converting boolean-like fields to proper Booleans.
- Treating protocol codes as nominal categories rather than continuous numbers.
- Deriving normalized flag bit vectors instead of relying on exact hex strings.
- Replacing high-cardinality raw payloads with privacy-preserving summaries such as length, printable ratio, byte diversity, entropy, and text/binary indicators.

```mermaid
flowchart TD
RawValue["Raw TShark Field"] --> ApplicabilityCheck{"Packet-applicable?"}
ApplicabilityCheck --> |No| NotApplicable["Status: not_applicable"]
ApplicabilityCheck --> |Yes| DecodeCheck{"Decoded successfully?"}
DecodeCheck --> |No| CouldNotDecode["Status: could_not_decode"]
DecodeCheck --> |Yes| HasValue{"Has value?"}
HasValue --> |No| ApplicableMissing["Status: applicable_but_missing"]
HasValue --> |Yes| IsZero{"Is valid zero/false/empty?"}
IsZero --> |Yes| ValidZero["Status: valid_zero"]
IsZero --> |No| Present["Status: present"]
```

**Diagram sources**
- [feature_design.json:510-540](file://feature_design.json#L510-L540)
- [experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md:128-194](file://experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md#L128-L194)

**Section sources**
- [feature_design.json:510-540](file://feature_design.json#L510-L540)
- [feature_design.json:384-508](file://feature_design.json#L384-L508)
- [experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md:128-194](file://experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md#L128-L194)

### Packet Applicability and Feature Relationships
The design documents define which features are expected, conditional, or not applicable for each MQTT control packet type.

| Packet | Expected Fields | Conditional Fields | Notes |
|---|---|---|---|
| CONNECT | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, CONNECT flags, keep-alive, protocol name/version | Will QoS, Will retain, Will message, Will topic and lengths | Will fields depend on `willflag == 1`; all four Will columns are empty in observed training sources. |
| CONNACK | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, CONNACK flags and result code | None | Session Present and reserved bits are part of CONNACK flags. |
| PUBLISH | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, payload, QoS, duplicate, retain | Message ID when QoS > 0 | Source data has a small exception where some non-PUBLISH rows may carry related fields. |
| SUBSCRIBE | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, message ID, requested QoS | None | Every valid SUBSCRIBE includes at least one topic filter and requested QoS pair. |
| SUBACK | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, message ID, granted QoS/result code | None | Return codes correspond to subscription filters. |
| PINGREQ | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` | None | Rare source presence of duplicate, payload, or QoS was observed; validate before generalizing. |
| PINGRESP | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` | None | Minimal control packet. |
| DISCONNECT | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` | None | Teardown signal. |
| TCP without decoded MQTT | `tcp.flags`, `tcp.time_delta`, `tcp.len` | None | Missing `mqtt.msgtype` may mean non-MQTT TCP or failed decoding. |

```mermaid
flowchart TD
MsgType["mqtt.msgtype"] --> CONNECT["CONNECT"]
MsgType --> CONNACK["CONNACK"]
MsgType --> PUBLISH["PUBLISH"]
MsgType --> SUBSCRIBE["SUBSCRIBE"]
MsgType --> SUBACK["SUBACK"]
MsgType --> PINGREQ["PINGREQ"]
MsgType --> PINGRESP["PINGRESP"]
MsgType --> DISCONNECT["DISCONNECT"]
MsgType --> Other["TCP without decoded MQTT"]
CONNECT --> WillCheck{"Will flag set?"}
WillCheck --> |Yes| WillFields["Will message/topic and lengths"]
WillCheck --> |No| NoWill["Will fields not applicable"]
```

**Diagram sources**
- [feature_design.json:542-651](file://feature_design.json#L542-L651)

**Section sources**
- [feature_design.json:542-651](file://feature_design.json#L542-L651)
- [experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md:198-246](file://experiments/experimental_v1/FEATURE_CONTRACT_DESIGN.md#L198-L246)

### Relationship to the ML Model
The 33 features are the direct input contract for the baseline Random Forest model:

1. **Schema**: `features.json` defines the exact 33 field names and their order.
2. **Extraction**: `FeatureExtractor` produces a CSV with those 33 columns.
3. **Validation**: `FeatureValidator` checks column presence, missing values, basic numeric ranges, and unseen categories.
4. **Preprocessing**: `FrozenCategoryEncoder` fills missing values with zero and maps each column to a frozen category index.
5. **Model**: The Random Forest receives a float32 matrix of shape `(n_samples, 33)`.

```mermaid
graph LR
Schema["features.json<br/>33 field names"] --> Extractor["FeatureExtractor"]
Extractor --> CSV["CSV with 33 columns"]
CSV --> Validator["FeatureValidator"]
CSV --> Encoder["FrozenCategoryEncoder"]
Encoder --> Model["Random Forest"]
```

**Diagram sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-35](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L35)

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_extractor.py:42-113](file://src/feature_extractor.py#L42-L113)
- [src/feature_validator.py:45-211](file://src/feature_validator.py#L45-L211)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)

## Dependency Analysis
The main dependencies between components are:

```mermaid
graph TB
FeaturesJSON["features.json"] --> Extractor["FeatureExtractor.DEFAULT_FEATURES"]
FeaturesJSON --> Preprocessing["preprocessing.FEATURES"]
Extractor --> Validator["FeatureValidator.EXPECTED_FEATURES"]
Preprocessing --> Model["Random Forest"]
Validator --> Model
```

**Diagram sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

Coupling and cohesion observations:
- The three major components (`features.json`, `FeatureExtractor`, `preprocessing.py`) share the same 33-field order, creating tight coupling around schema stability.
- `FeatureValidator` mirrors the expected feature list, adding another hard dependency on the baseline schema.
- Cohesion is strong within each component: extraction, validation, and preprocessing each focus on one stage of the pipeline.
- External dependency risk centers on TShark field semantics, version differences, and historical CSV formatting.

**Section sources**
- [models/rf_baseline_seed7/20261015_151127/features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [src/feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [src/feature_validator.py:45-80](file://src/feature_validator.py#L45-L80)
- [models/rf_baseline_seed7/20261015_151127/preprocessing.py:6-16](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L16)

## Performance Considerations
- **Extraction cost**: TShark processes the entire PCAP and exports all requested fields. Large captures can be expensive in CPU and memory.
- **String-heavy schema**: The extractor reads all fields as strings, which avoids premature parsing but increases downstream conversion work.
- **High-cardinality payload**: `mqtt.msg` can contain many distinct payload strings, making exact-category encoding expensive and brittle for unseen payloads.
- **Timing precision**: `tcp.time_delta` has many distinct values in the baseline vocabulary; exact matching does not generalize well to new captures.
- **Validation scope**: Current validation checks are lightweight and do not enforce full protocol validity for every field.

Recommendations grounded in the repository design:
- Use numeric representations for lengths and durations where possible.
- Replace exact hex flag strings with validated integer masks and documented bit indicators.
- Replace raw payloads with bounded statistical summaries for future models.
- Fit any transforms only on training folds to avoid leakage.

**Section sources**
- [feature_design.json:19-508](file://feature_design.json#L19-L508)
- [src/feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [FEATURE_REPRESENTATION_COMPARISON.md:165-191](file://FEATURE_REPRESENTATION_COMPARISON.md#L165-L191)

## Troubleshooting Guide

### Common Extraction Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| TShark not found | Incorrect executable path or missing installation | Provide a valid `tshark_path` or install Wireshark/TShark. |
| No MQTT packets found | Display filter excluded all packets or PCAP contains unrelated traffic | Adjust `display_filter` or inspect PCAP content. |
| Wrong number of columns | TShark version or field availability changed | Pin TShark version and verify field registry. |
| Column order mismatch | TShark reordered fields unexpectedly | Ensure `-e` order matches expected schema and add ordering validation. |
| Empty DataFrame | PCAP contained no MQTT traffic or filter was too restrictive | Inspect raw PCAP and relax filter temporarily for diagnostics. |

### Common Validation Issues
| Symptom | Likely Cause | Resolution |
|---|---|---|
| Missing columns | Extractor produced different columns | Compare actual columns with `EXPECTED_FEATURES`. |
| Unseen categories | New TShark output format or new protocol values | Update frozen categories or normalize fields before encoding. |
| Completely empty rows | Export artifact or parser issue | Investigate row provenance and TShark output. |
| Out-of-range numeric warnings | Malformed or unexpected values | Validate against protocol ranges and missingness states. |

### Missingness Diagnostics
Use the validator’s missing-value statistics and unseen-category statistics to identify whether blanks come from:
- Protocol-inapplicable fields.
- Decoder failures.
- Export omissions.
- New protocol values outside the frozen vocabulary.

**Section sources**
- [src/feature_extractor.py:122-164](file://src/feature_extractor.py#L122-L164)
- [src/feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [src/feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [src/feature_validator.py:260-348](file://src/feature_validator.py#L260-L348)

## Conclusion
The MQTTGuard `features.json` schema is a compact, ordered contract for extracting 33 TCP and MQTT fields from PCAP files using TShark. It is designed for compatibility with a frozen Random Forest baseline rather than for modern machine-learning best practices. The current pipeline preserves raw TShark strings, fills missing values with zero, and maps categories using a frozen vocabulary.

For future work, the repository’s design documentation recommends:
- Explicit missingness states instead of silent zero-filling.
- Normalized flag masks and Boolean indicators.
- Numeric treatment for lengths and durations.
- Privacy-preserving payload summaries.
- Strict validation of protocol applicability and value domains.
- Capture/session-aware splits and evaluation metrics beyond accuracy.

Until those changes are implemented and approved, the 33-feature schema should be treated as a stable baseline interface, not as a fully generalized feature engineering specification.