# Feature Definitions & Calculations

<cite>
**Referenced Files in This Document**
- [feature_extractor.py](file://src/feature_extractor.py)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [train_rf.py](file://models/rf_baseline_seed7/20261015_151127/train_rf.py)
- [feature_design.json](file://experiments/phase_3a_feature_design/feature_design.json)
- [comparison_summary.json](file://results/filter_compatibility_20261108/comparison_summary.json)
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
This document defines the 33 TCP/MQTT features extracted by MQTTGuard and explains how they are derived from raw packet captures, transformed into model inputs, and used for anomaly detection. The features come from TShark field extraction and are consumed by a frozen preprocessing pipeline that encodes categorical values before Random Forest classification.

The 33 features fall into four logical groups:
- TCP-level features: `tcp.flags`, `tcp.time_delta`, `tcp.len`
- MQTT connection features: `mqtt.conack.*`, `mqtt.conflag.*`
- MQTT message features: `mqtt.msg*`, `mqtt.qos`, `mqtt.retain`
- MQTT protocol features: `mqtt.proto_len`, `mqtt.protoname`

These features capture transport-layer behavior, MQTT control-plane options, payload characteristics, and protocol metadata. Together, they allow the model to distinguish legitimate MQTT sessions from anomalies such as flooding, DoS, malformed packets, slow attacks, and brute-force attempts.

## Project Structure
MQTTGuard’s feature definition is implemented in three layers:
1. **Extraction layer**: `FeatureExtractor` invokes TShark to export the exact 33 fields in a fixed order.
2. **Baseline schema**: `features.json` records the canonical column order expected by the model.
3. **Preprocessing layer**: `FrozenCategoryEncoder` fills missing values with zero and maps each feature to a frozen category vocabulary.

```mermaid
graph TB
PCAP["PCAP / PCAPNG"] --> TShark["TShark field export"]
TShark --> CSV["CSV with 33 columns"]
CSV --> Preprocess["FrozenCategoryEncoder<br/>fillna(0) + frozen categories"]
Preprocess --> Model["Random Forest classifier"]
Model --> Label["Anomaly class label"]
```

**Diagram sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:6-34](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L34)

**Section sources**
- [feature_extractor.py:1-77](file://src/feature_extractor.py#L1-L77)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:1-34](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L1-L34)

## Core Components
The core components responsible for defining and producing the 33 features are:

| Component | Responsibility | Key Behavior |
|---|---|---|
| `FeatureExtractor.DEFAULT_FEATURES` | Declares the 33 feature names and their required order | Used when no external `features.json` is provided |
| `FeatureExtractor.extract_from_pcap` | Runs TShark and writes a CSV with exactly 33 columns | Validates column count and ordering |
| `features.json` | Saved baseline feature order | Enforced by training and preprocessing code |
| `FrozenCategoryEncoder` | Converts raw CSV rows into numeric model inputs | Fills nulls with zero and rejects unseen categories |
| `train_rf.py` | Reads the same 33-feature schema during training | Confirms the preprocessing contract |

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf.py:116-155](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L116-L155)

## Architecture Overview
The end-to-end flow from packet capture to model input is:

```mermaid
sequenceDiagram
participant User as "User"
participant Extractor as "FeatureExtractor"
participant TShark as "TShark"
participant CSV as "Output CSV"
participant Encoder as "FrozenCategoryEncoder"
participant RF as "Random Forest"
User->>Extractor : extract_from_pcap(pcap_path, output_csv_path)
Extractor->>TShark : run with -e for all 33 features
TShark-->>Extractor : tabular field output
Extractor->>CSV : write DataFrame with 33 columns
User->>Encoder : transform(raw CSV DataFrame)
Encoder->>Encoder : fillna(0)
Encoder->>Encoder : map to frozen categories
Encoder-->>RF : float32 matrix
RF-->>User : predicted class
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)
- [train_rf.py:146-155](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L155)

## Detailed Component Analysis

### TCP-Level Features

#### `tcp.flags`
- **Data type:** Object (hexadecimal string mask).
- **Semantic meaning:** TCP control-flag mask exported by TShark. It represents the combination of TCP flags present on the frame.
- **Calculation method:** Not computed by MQTTGuard; it is directly exported by TShark. The value is treated as an exact category in the baseline.
- **Applicability:** TCP records where the TCP header is decoded.
- **Missingness:** A blank or unavailable value must not be interpreted as an all-zero flag mask unless packet evidence confirms it.
- **Typical legitimate pattern:** Standard handshake combinations such as SYN, SYN-ACK, ACK, PSH-ACK, FIN-ACK.
- **Typical malicious pattern:** Unusual or repeated flag combinations may indicate scanning, half-open connections, or malformed traffic.
- **Relationship to anomaly detection:** Flag combinations help identify abnormal TCP session setup or teardown behavior.

**Section sources**
- [feature_design.json:21-30](file://experiments/phase_3a_feature_design/feature_design.json#L21-L30)
- [comparison_summary.json:353-363](file://results/filter_compatibility_20261108/comparison_summary.json#L353-L363)

#### `tcp.time_delta`
- **Data type:** Float64.
- **Semantic meaning:** Time interval between the current frame and the previous frame in the same TCP stream.
- **Calculation method:** Provided by TShark; MQTTGuard does not compute it. It requires prior-frame context within a TCP stream.
- **Applicability:** TCP stream frames where a previous frame exists.
- **Missingness:** Missing means the delta could not be calculated or was not exported; it is not automatically zero.
- **Typical legitimate pattern:** Small positive intervals reflecting normal request-response pacing.
- **Typical malicious pattern:** Extremely small intervals can indicate rapid bursts; irregular or negative deltas may reflect capture artifacts or reordering.
- **Relationship to anomaly detection:** Timing helps detect flood-like bursts, slowloris-style delays, and abnormal inter-packet timing.

**Section sources**
- [feature_design.json:32-41](file://experiments/phase_3a_feature_design/feature_design.json#L32-L41)
- [comparison_summary.json:365-375](file://results/filter_compatibility_20261108/comparison_summary.json#L365-L375)

#### `tcp.len`
- **Data type:** Int64.
- **Semantic meaning:** TCP payload length in bytes.
- **Calculation method:** Exported by TShark; MQTTGuard does not recalculate it.
- **Applicability:** TCP records.
- **Missingness:** Zero is a valid payload length and must be distinguished from missing or unavailable data.
- **Typical legitimate pattern:** Small CONNECT/PUBLISH payloads, larger publish payloads depending on application content.
- **Typical malicious pattern:** Very large or highly variable payload lengths may indicate buffer abuse, malformed packets, or data exfiltration.
- **Relationship to anomaly detection:** Payload size helps separate normal MQTT messages from oversized or anomalous segments.

**Section sources**
- [feature_design.json:43-52](file://experiments/phase_3a_feature_design/feature_design.json#L43-L52)
- [comparison_summary.json:376-386](file://results/filter_compatibility_20261108/comparison_summary.json#L376-L386)

### MQTT Connection Features

#### `mqtt.conack.flags`
- **Data type:** Object (hexadecimal string).
- **Semantic meaning:** CONNACK flags byte.
- **Calculation method:** Exported by TShark from decoded CONNACK packets.
- **Applicability:** CONNACK (message type 2).
- **Missingness:** Only applicable to decoded CONNACK; absent elsewhere.
- **Typical legitimate pattern:** Valid flag combinations for successful or rejected connection acknowledgment.
- **Typical malicious pattern:** Invalid or unexpected flag combinations may indicate malformed or nonstandard CONNACK responses.
- **Relationship to anomaly detection:** Helps validate broker response structure during connection establishment.

**Section sources**
- [feature_design.json:54-63](file://experiments/phase_3a_feature_design/feature_design.json#L54-L63)

#### `mqtt.conack.flags.reserved`
- **Data type:** Float64.
- **Semantic meaning:** Reserved bit inside the CONNACK flags byte.
- **Calculation method:** Extracted from the CONNACK flags field by TShark.
- **Applicability:** CONNACK (message type 2).
- **Missingness:** Only defined when the relevant CONNACK field was decoded.
- **Typical legitimate pattern:** Boolean indicator consistent with protocol-defined reserved-bit usage.
- **Typical malicious pattern:** Unexpected reserved-bit values may signal malformed or noncompliant packets.
- **Relationship to anomaly detection:** Reserved bits should generally be validated rather than modeled as continuous magnitudes.

**Section sources**
- [feature_design.json:65-74](file://experiments/phase_3a_feature_design/feature_design.json#L65-L74)

#### `mqtt.conack.flags.sp`
- **Data type:** Float64.
- **Semantic meaning:** Session Present flag in CONNACK.
- **Calculation method:** Extracted from CONNACK by TShark.
- **Applicability:** CONNACK (message type 2).
- **Missingness:** Not applicable outside CONNACK.
- **Typical legitimate pattern:** Indicates whether the broker retained session state.
- **Typical malicious pattern:** Inconsistent session-state signaling across repeated connections may indicate session manipulation.
- **Relationship to anomaly detection:** Session behavior is useful for distinguishing normal reconnect patterns from suspicious reuse or rejection.

**Section sources**
- [feature_design.json:76-85](file://experiments/phase_3a_feature_design/feature_design.json#L76-L85)

#### `mqtt.conack.val`
- **Data type:** Float64.
- **Semantic meaning:** CONNACK return/result code.
- **Calculation method:** Exported by TShark from CONNACK.
- **Applicability:** CONNACK (message type 2).
- **Missingness:** Only applicable to CONNACK; absence is not a valid result code.
- **Typical legitimate pattern:** Accepted or standard error codes.
- **Typical malicious pattern:** Repeated unauthorized or malformed result codes may indicate failed authentication or malformed requests.
- **Relationship to anomaly detection:** Result codes are central to detecting authentication failures and malformed connection attempts.

**Section sources**
- [feature_design.json:87-96](file://experiments/phase_3a_feature_design/feature_design.json#L87-L96)

#### `mqtt.conflag.cleansess`
- **Data type:** Float64.
- **Semantic meaning:** CONNECT Clean Session indicator.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT.
- **Typical legitimate pattern:** Boolean indicator matching client session policy.
- **Typical malicious pattern:** Abnormal clean-session behavior combined with other CONNECT flags may indicate resource exhaustion or session abuse.
- **Relationship to anomaly detection:** Helps characterize connection intent and session lifecycle.

**Section sources**
- [feature_design.json:98-107](file://experiments/phase_3a_feature_design/feature_design.json#L98-L107)

#### `mqtt.conflag.passwd`
- **Data type:** Float64.
- **Semantic meaning:** Password-present indicator in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT.
- **Typical legitimate pattern:** Boolean presence flag without exposing credential contents.
- **Typical malicious pattern:** Repeated password attempts or unusual combinations with username flags may indicate brute-force activity.
- **Relationship to anomaly detection:** Presence alone does not prove success, but combined with CONNACK results it supports brute-force detection.

**Section sources**
- [feature_design.json:109-118](file://experiments/phase_3a_feature_design/feature_design.json#L109-L118)

#### `mqtt.conflag.qos`
- **Data type:** Float64.
- **Semantic meaning:** Will QoS level in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1), associated with Will settings.
- **Missingness:** Applicable when CONNECT is decoded and Will settings are meaningful.
- **Typical legitimate pattern:** Small bounded QoS code.
- **Typical malicious pattern:** Out-of-range or inconsistent Will QoS values may indicate malformed CONNECT packets.
- **Relationship to anomaly detection:** Bounded protocol codes help detect malformed or nonstandard CONNECT structures.

**Section sources**
- [feature_design.json:120-129](file://experiments/phase_3a_feature_design/feature_design.json#L120-L129)

#### `mqtt.conflag.reserved`
- **Data type:** Float64.
- **Semantic meaning:** Reserved bit in CONNECT flags.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside a decoded CONNECT packet.
- **Typical legitimate pattern:** Boolean indicator consistent with protocol rules.
- **Typical malicious pattern:** Invalid reserved-bit values may indicate malformed packets.
- **Relationship to anomaly detection:** Reserved bits should be validated rather than treated as continuous measurements.

**Section sources**
- [feature_design.json:131-140](file://experiments/phase_3a_feature_design/feature_design.json#L131-L140)

#### `mqtt.conflag.retain`
- **Data type:** Float64.
- **Semantic meaning:** Will Retain indicator in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1), associated with Will settings.
- **Missingness:** Not applicable outside CONNECT or when Will settings do not apply.
- **Typical legitimate pattern:** Boolean indicator consistent with Will configuration.
- **Typical malicious pattern:** Unexpected retain behavior combined with Will topic/message may indicate misuse of persistent messaging.
- **Relationship to anomaly detection:** Will-related flags help detect abnormal broker-side persistence behavior.

**Section sources**
- [feature_design.json:142-151](file://experiments/phase_3a_feature_design/feature_design.json#L142-L151)

#### `mqtt.conflag.uname`
- **Data type:** Float64.
- **Semantic meaning:** Username-present indicator in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT.
- **Typical legitimate pattern:** Boolean presence flag without exposing username contents.
- **Typical malicious pattern:** Repeated username variations or missing credentials with password flags may indicate credential probing.
- **Relationship to anomaly detection:** Supports authentication-related anomaly detection without storing sensitive identity data.

**Section sources**
- [feature_design.json:153-162](file://experiments/phase_3a_feature_design/feature_design.json#L153-L162)

#### `mqtt.conflag.willflag`
- **Data type:** Float64.
- **Semantic meaning:** Will-present indicator in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT.
- **Typical legitimate pattern:** Boolean indicating whether Will properties are present.
- **Typical malicious pattern:** Will enabled with suspicious topics or payloads may indicate abuse of broker cleanup behavior.
- **Relationship to anomaly detection:** Will presence governs applicability of related Will fields and helps detect misuse.

**Section sources**
- [feature_design.json:164-173](file://experiments/phase_3a_feature_design/feature_design.json#L164-L173)

#### `mqtt.conflags`
- **Data type:** Object (hexadecimal string).
- **Semantic meaning:** CONNECT flags byte.
- **Calculation method:** Exported by TShark from CONNECT.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Only applicable to decoded CONNECT.
- **Typical legitimate pattern:** Consistent flag mask matching component CONNECT flags.
- **Typical malicious pattern:** Mask inconsistencies or invalid combinations may indicate malformed CONNECT packets.
- **Relationship to anomaly detection:** Whole-mask representation complements individual CONNECT flag features.

**Section sources**
- [feature_design.json:175-184](file://experiments/phase_3a_feature_design/feature_design.json#L175-L184)

### MQTT Message Features

#### `mqtt.dupflag`
- **Data type:** Float64.
- **Semantic meaning:** DUP indicator when defined for the decoded packet.
- **Calculation method:** Extracted by TShark; applicability depends on packet type.
- **Applicability:** Packet-dependent; observed mainly on PUBLISH.
- **Missingness:** Empty is not false; applicability must be considered.
- **Typical legitimate pattern:** DUP set when a client retries a message.
- **Typical malicious pattern:** Excessive duplication may indicate unreliable networks or deliberate flooding.
- **Relationship to anomaly detection:** Duplication rate helps distinguish retry behavior from abuse.

**Section sources**
- [feature_design.json:186-195](file://experiments/phase_3a_feature_design/feature_design.json#L186-L195)

#### `mqtt.hdrflags`
- **Data type:** Object (hexadecimal string).
- **Semantic meaning:** MQTT fixed-header flags byte.
- **Calculation method:** Exported by TShark from decoded MQTT packets.
- **Applicability:** Decoded MQTT control packets.
- **Missingness:** A TCP record without MQTT decode is unknown, not a zero header.
- **Typical legitimate pattern:** Valid header flags for the specific MQTT message type.
- **Typical malicious pattern:** Malformed or unsupported header flags may indicate crafted packets.
- **Relationship to anomaly detection:** Header flags provide structural validation for MQTT packets.

**Section sources**
- [feature_design.json:197-206](file://experiments/phase_3a_feature_design/feature_design.json#L197-L206)

#### `mqtt.kalive`
- **Data type:** Float64.
- **Semantic meaning:** Keep Alive duration in CONNECT.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Valid zero must differ from absent or undecoded.
- **Typical legitimate pattern:** Reasonable keep-alive intervals.
- **Typical malicious pattern:** Extremely small or zero keep-alive values may indicate connection abuse or evasion.
- **Relationship to anomaly detection:** Keep-alive behavior helps detect idle abuse or rapid connection churn.

**Section sources**
- [feature_design.json:208-217](file://experiments/phase_3a_feature_design/feature_design.json#L208-L217)

#### `mqtt.len`
- **Data type:** Float64.
- **Semantic meaning:** MQTT Remaining Length in bytes.
- **Calculation method:** Extracted from decoded MQTT packets by TShark.
- **Applicability:** Decoded MQTT control packets.
- **Missingness:** Valid zero differs from missing or undecoded.
- **Typical legitimate pattern:** Remaining length consistent with the MQTT PDU structure.
- **Typical malicious pattern:** Mismatched remaining length may indicate truncated or malformed packets.
- **Relationship to anomaly detection:** Remaining length is a key structural validation feature.

**Section sources**
- [feature_design.json:219-228](file://experiments/phase_3a_feature_design/feature_design.json#L219-L228)

#### `mqtt.msg`
- **Data type:** Object in payload-bearing sources; float64 after fill in sources without payload values.
- **Semantic meaning:** MQTT payload content.
- **Calculation method:** Exported by TShark; historical source strings are high-cardinality and exact-matched.
- **Applicability:** Primarily PUBLISH; source data has limited exceptions.
- **Missingness:** Must distinguish valid zero-byte payload, unavailable payload, non-applicable packets, undecoded packets, and encrypted traffic.
- **Typical legitimate pattern:** Application-specific JSON, text, or binary payloads.
- **Typical malicious pattern:** Extremely long, random, encrypted, or malformed payloads may indicate injection, fuzzing, or data exfiltration.
- **Relationship to anomaly detection:** Payload characteristics help detect malformed, oversized, or suspicious message content.

**Section sources**
- [feature_design.json:230-239](file://experiments/phase_3a_feature_design/feature_design.json#L230-L239)

#### `mqtt.msgid`
- **Data type:** Float64.
- **Semantic meaning:** Protocol message identifier used for correlation.
- **Calculation method:** Extracted by TShark where applicable.
- **Applicability:** Observed in PUBACK, PUBREC, SUBSCRIBE, SUBACK, and some PUBLISH rows.
- **Missingness:** Not applicable for all packets; absence is not a valid identifier.
- **Typical legitimate pattern:** Sequential or session-local identifiers.
- **Typical malicious pattern:** Rapidly changing or out-of-range identifiers may indicate malformed or replayed messages.
- **Relationship to anomaly detection:** Identifier patterns support transaction-aware analysis but require careful handling to avoid leakage.

**Section sources**
- [feature_design.json:241-250](file://experiments/phase_3a_feature_design/feature_design.json#L241-L250)

#### `mqtt.msgtype`
- **Data type:** Float64.
- **Semantic meaning:** MQTT control-packet type code.
- **Calculation method:** Extracted by TShark from decoded MQTT packets.
- **Applicability:** All decoded MQTT control packets; absent when no MQTT type was extracted.
- **Missingness:** Missing must not be converted to a valid type code.
- **Typical legitimate pattern:** Standard MQTT message types such as CONNECT, CONNACK, PUBLISH, SUBSCRIBE, SUBACK, PINGREQ, PINGRESP, DISCONNECT.
- **Typical malicious pattern:** Unknown or reserved message types may indicate malformed or crafted packets.
- **Relationship to anomaly detection:** Message type is foundational for interpreting other MQTT fields.

**Section sources**
- [feature_design.json:252-261](file://experiments/phase_3a_feature_design/feature_design.json#L252-L261)

#### `mqtt.qos`
- **Data type:** Float64.
- **Semantic meaning:** Quality of Service level.
- **Calculation method:** Extracted by TShark where applicable.
- **Applicability:** Observed primarily on PUBLISH; other cases depend on protocol version and dissector behavior.
- **Missingness:** Not applicable for all packets; absence is not a valid QoS level.
- **Typical legitimate pattern:** Small bounded QoS codes.
- **Typical malicious pattern:** Out-of-range or inconsistent QoS values may indicate malformed packets.
- **Relationship to anomaly detection:** QoS helps distinguish normal delivery semantics from malformed or abusive traffic.

**Section sources**
- [feature_design.json:285-294](file://experiments/phase_3a_feature_design/feature_design.json#L285-L294)

#### `mqtt.retain`
- **Data type:** Float64.
- **Semantic meaning:** Retain indicator.
- **Calculation method:** Extracted by TShark where applicable.
- **Applicability:** Observed on PUBLISH; applicability depends on protocol/version.
- **Missingness:** Missing does not mean false.
- **Typical legitimate pattern:** Boolean retain setting for persistent messages.
- **Typical malicious pattern:** Excessive retain usage may indicate storage abuse or stale-topic flooding.
- **Relationship to anomaly detection:** Retain behavior helps detect misuse of broker persistence.

**Section sources**
- [feature_design.json:296-305](file://experiments/phase_3a_feature_design/feature_design.json#L296-L305)

### MQTT Protocol Features

#### `mqtt.proto_len`
- **Data type:** Float64.
- **Semantic meaning:** Protocol-name length in bytes.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT; absence differs from an empty or malformed name.
- **Typical legitimate pattern:** Length matching the actual protocol name.
- **Typical malicious pattern:** Length/name mismatches may indicate malformed CONNECT packets.
- **Relationship to anomaly detection:** Length consistency validates protocol-name parsing.

**Section sources**
- [feature_design.json:263-272](file://experiments/phase_3a_feature_design/feature_design.json#L263-L272)

#### `mqtt.protoname`
- **Data type:** Object.
- **Semantic meaning:** MQTT protocol name.
- **Calculation method:** Extracted from CONNECT by TShark.
- **Applicability:** CONNECT (message type 1).
- **Missingness:** Not applicable outside CONNECT; absence differs from decode failure.
- **Typical legitimate pattern:** Standard protocol names such as MQTT.
- **Typical malicious pattern:** Unknown or malformed protocol names may indicate crafted or incompatible clients.
- **Relationship to anomaly detection:** Protocol name helps validate client compatibility and detect nonstandard implementations.

**Section sources**
- [feature_design.json:274-283](file://experiments/phase_3a_feature_design/feature_design.json#L274-L283)

## Dependency Analysis
The 33 features form a dependency graph between transport-layer fields, MQTT control fields, and payload metadata:

```mermaid
graph TB
TCP["TCP Layer"] --> Flags["tcp.flags"]
TCP --> Delta["tcp.time_delta"]
TCP --> Len["tcp.len"]
MQTT["MQTT Layer"] --> MsgType["mqtt.msgtype"]
MQTT --> HdrFlags["mqtt.hdrflags"]
MQTT --> MqttLen["mqtt.len"]
Connect["CONNECT"] --> ConFlags["mqtt.conflags"]
Connect --> ConFlagBits["mqtt.conflag.*"]
Connect --> Kalive["mqtt.kalive"]
Connect --> ProtoLen["mqtt.proto_len"]
Connect --> Protoname["mqtt.protoname"]
Connack["CONNACK"] --> ConackFlags["mqtt.conack.flags"]
Connack --> ConackVal["mqtt.conack.val"]
Publish["PUBLISH"] --> Msg["mqtt.msg"]
Publish --> Qos["mqtt.qos"]
Publish --> Retain["mqtt.retain"]
Publish --> Dup["mqtt.dupflag"]
Publish --> MsgId["mqtt.msgid"]
Subscribe["SUBSCRIBE"] --> SubQos["mqtt.sub.qos"]
Suback["SUBACK"] --> SubackQos["mqtt.suback.qos"]
```

**Diagram sources**
- [feature_design.json:542-651](file://experiments/phase_3a_feature_design/feature_design.json#L542-L651)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

**Section sources**
- [feature_design.json:542-651](file://experiments/phase_3a_feature_design/feature_design.json#L542-L651)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Performance Considerations
- **Extraction cost:** TShark performs protocol dissection and field export; large PCAP files may take significant time.
- **Parsing cost:** MQTTGuard reads TShark output as strings and validates column counts before writing CSV.
- **Preprocessing cost:** The baseline fills missing values with zero and converts every feature to a frozen category code.
- **Model cost:** Random Forest training and inference operate on the encoded float32 matrix.
- **Scalability risks:** High-cardinality features like `mqtt.msg` and `mqtt.protoname` rely on exact categories; new values cause unseen-category errors in the frozen encoder.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Extraction Issues
- **TShark not found:** The extractor raises a runtime error if TShark cannot be executed.
- **No MQTT packets:** A warning is recorded when the display filter finds no MQTT traffic.
- **Column mismatch:** The parser enforces exactly 33 columns and renames them to the expected feature order.
- **Unexpected columns:** Extra columns generate warnings but do not stop extraction.

**Section sources**
- [feature_extractor.py:122-146](file://src/feature_extractor.py#L122-L146)
- [feature_extractor.py:216-271](file://src/feature_extractor.py#L216-L271)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_extractor.py:339-380](file://src/feature_extractor.py#L339-L380)

### Common Preprocessing Issues
- **Unseen categories:** The frozen encoder explicitly rejects values not present in the saved category vocabulary.
- **Missing values:** All features are filled with zero before category encoding.
- **Wrong input shape:** The encoder expects a pandas DataFrame with the 33 named features.
- **Training vs prediction mismatch:** Training fills nulls with zero and builds global categories; prediction uses the saved categories only.

**Section sources**
- [preprocessing.py:28-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L60)
- [train_rf.py:146-155](file://models/rf_baseline_seed7/20261015_151127/train_rf.py#L146-L155)

### Typical Legitimate vs Malicious Patterns
| Feature Group | Legitimate Pattern | Malicious Pattern | Detection Role |
|---|---|---|---|
| TCP flags | Standard handshake and data-transfer flags | Unusual or repeated flag combinations | Detect malformed or abnormal TCP behavior |
| TCP time delta | Normal inter-packet intervals | Bursts or irregular timing | Detect floods, slow attacks, or capture artifacts |
| TCP length | Expected payload sizes | Oversized or erratic payloads | Detect malformed or abusive segments |
| MQTT connection flags | Valid CONNECT/CONNACK options | Invalid or inconsistent flags | Detect malformed connection attempts |
| MQTT message flags | Normal DUP/retain/QoS behavior | Excessive duplication or invalid QoS | Detect flooding or malformed messages |
| MQTT protocol fields | Valid protocol name and length | Unknown protocol name or mismatched length | Detect nonstandard or crafted clients |

[No sources needed since this section summarizes conceptual patterns]

## Conclusion
MQTTGuard extracts 33 TShark-based features that span TCP transport behavior, MQTT connection options, message characteristics, and protocol metadata. The extraction preserves the original field representations, while the baseline preprocessing converts them into a frozen categorical representation with zero-filled missing values. For robust future modeling, the design recommends normalized flag masks, explicit Boolean indicators, numeric length/duration fields, and payload-derived summaries that generalize beyond exact-string categories. These features collectively enable anomaly detection across connection establishment, message publishing, subscription handling, and transport-layer abuse.

[No sources needed since this section summarizes without analyzing specific files]