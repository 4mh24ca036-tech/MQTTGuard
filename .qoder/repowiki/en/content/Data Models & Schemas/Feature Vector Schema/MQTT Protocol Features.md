# MQTT Protocol Features

<cite>
**Referenced Files in This Document**
- [feature_design.json](file://feature_design.json)
- [feature_extractor.py](file://src/feature_extractor.py)
- [feature_validator.py](file://src/feature_validator.py)
- [preprocessing.py](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py)
- [features.json](file://models/rf_baseline_seed7/20261015_151127/features.json)
- [generate_and_verify.py](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py)
- [byte_calculations.txt](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/byte_calculations.txt)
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
This document specifies the 30 MQTT-related fields used by the MQTTGuard feature vector and explains how they represent connection, message control, payload, and will-message aspects of MQTT traffic. It also documents mixed input types (numeric and hexadecimal string formats), known-value constraints for low-cardinality fields, semantic meanings according to MQTT protocol concepts, and how these features support classification of attack patterns such as denial-of-service, flooding, and malformed messages.

The project’s baseline model uses a fixed 33-column schema that includes TCP fields plus the 30 MQTT fields described here. The design document establishes that the current representation is brittle for unseen values, recommends normalized numeric or Boolean representations, and defines explicit missingness states such as not-applicable, applicable-but-missing, could-not-decode, and unknown.

**Section sources**
- [feature_design.json:1-18](file://feature_design.json#L1-L18)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [features.json:1-35](file://models/rf_baseline_seed7/20261015_151127/features.json#L1-L35)

## Project Structure
The MQTT protocol layer documentation is grounded in three layers:

1. **Extraction layer**: TShark extracts raw field values into CSV columns with the exact 33-feature order expected by downstream preprocessing.
2. **Validation layer**: The validator checks column presence, value ranges, and compatibility with the frozen category vocabulary used by the trained Random Forest.
3. **Design layer**: The Phase 3A design document describes the semantic meaning, applicability, recommended future representation, and risks for each feature.

```mermaid
graph TB
PCAP["PCAP / PCAPNG Capture"] --> Extractor["FeatureExtractor<br/>TShark field extraction"]
Extractor --> CSV["CSV with 33 columns"]
CSV --> Validator["FeatureValidator<br/>Column and value validation"]
Validator --> Preprocessing["FrozenCategoryEncoder<br/>Exact category encoding"]
Preprocessing --> Model["Random Forest classifier"]
Design["Phase 3A Feature Design<br/>Semantic and representation rules"] --> Extractor
Design --> Validator
```

**Diagram sources**
- [feature_extractor.py:33-40](file://src/feature_extractor.py#L33-L40)
- [feature_validator.py:37-43](file://src/feature_validator.py#L37-L43)
- [preprocessing.py:28-35](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L35)
- [feature_design.json:14-18](file://feature_design.json#L14-L18)

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_validator.py:37-143](file://src/feature_validator.py#L37-L143)
- [preprocessing.py:6-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L6-L25)

## Core Components
The core components relevant to MQTT protocol features are:

| Component | Responsibility | Relevance to MQTT Features |
|---|---|---|
| `FeatureExtractor` | Calls TShark to extract exactly 33 fields from PCAP/PCAPNG files | Produces raw MQTT fields such as `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.qos`, `mqtt.retain`, `mqtt.msg`, `mqtt.msgid`, `mqtt.len`, `mqtt.proto_len`, and all CONNECT/CONNACK/will fields |
| `FeatureValidator` | Validates extracted data against expected columns, ranges, and frozen categories | Detects unseen hex strings, invalid numeric codes, missing MQTT fields, and incompatible records |
| `FrozenCategoryEncoder` | Encodes categorical values using a saved vocabulary without refitting | Enforces known-values constraints for fields like `mqtt.msgtype`, `mqtt.qos`, `mqtt.ver`, and header flag masks |
| Phase 3A design document | Defines semantics, packet applicability, missingness states, and recommended future representations | Provides the authoritative specification for the 30 MQTT fields |

**Section sources**
- [feature_extractor.py:33-113](file://src/feature_extractor.py#L33-L113)
- [feature_validator.py:37-143](file://src/feature_validator.py#L37-L143)
- [preprocessing.py:28-79](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L79)
- [feature_design.json:19-383](file://feature_design.json#L19-L383)

## Architecture Overview
The MQTT feature pipeline transforms captured packets into a fixed-length feature vector suitable for a Random Forest classifier.

```mermaid
sequenceDiagram
participant Capture as "PCAP Capture"
participant TShark as "TShark Dissector"
participant Extractor as "FeatureExtractor"
participant Validator as "FeatureValidator"
participant Encoder as "FrozenCategoryEncoder"
participant Model as "Random Forest"
Capture->>Extractor : Input PCAP file
Extractor->>TShark : Request 33 fields including MQTT fields
TShark-->>Extractor : Tabular field output
Extractor->>Extractor : Parse CSV and validate columns
Extractor-->>Validator : DataFrame with 33 columns
Validator->>Validator : Check columns, ranges, and categories
Validator-->>Encoder : Compatible feature rows
Encoder->>Model : Numeric feature vector
Model-->>Validator : Classification result
```

**Diagram sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)

## Detailed Component Analysis

### Connection-Related Features
Connection-related features describe the MQTT CONNECT and CONNACK handshake. They include flags, return codes, keep-alive timing, protocol name, and protocol version.

| Field | Semantic Meaning | Expected Applicability | Recommended Representation | Known Values and Constraints |
|---|---|---|---|---|
| `mqtt.conack.flags` | CONNACK flags byte containing reserved and Session Present bits | CONNACK (message type 2) | Validated integer mask; optional derived Boolean bits | Hex string or integer; Phase 2C confirmed integer equivalence for padded and short hex forms |
| `mqtt.conack.flags.reserved` | Reserved bit inside CONNACK flags | CONNACK (message type 2) | Boolean | True/false when decoded; not applicable outside CONNACK |
| `mqtt.conack.flags.sp` | Session Present flag in CONNACK | CONNACK (message type 2) | Boolean | True/false when decoded; absent outside CONNACK |
| `mqtt.conack.val` | CONNACK return/result code | CONNACK (message type 2) | Nominal categorical code | Finite set of protocol-defined codes; zero is valid and distinct from missing |
| `mqtt.conflag.cleansess` | Clean Session indicator in CONNECT | CONNECT (message type 1) | Boolean | True/false when CONNECT is decoded |
| `mqtt.conflag.passwd` | Password-present indicator in CONNECT | CONNECT (message type 1) | Boolean | Presence-only flag; does not contain password content |
| `mqtt.conflag.qos` | Will QoS level in CONNECT | CONNECT (message type 1), associated with Will settings | Discrete categorical/ordinal protocol code | Small bounded range; validated with `willflag` |
| `mqtt.conflag.reserved` | Reserved CONNECT flag bit | CONNECT (message type 1) | Boolean | Invalid/reserved states must not be collapsed to false |
| `mqtt.conflag.retain` | Will Retain flag in CONNECT | CONNECT (message type 1), associated with Will settings | Boolean | Valid only when Will applies |
| `mqtt.conflag.uname` | Username-present indicator in CONNECT | CONNECT (message type 1) | Boolean | Presence-only flag; does not contain username content |
| `mqtt.conflag.willflag` | Will-present indicator in CONNECT | CONNECT (message type 1) | Boolean | Governs applicability of will message/topic fields |
| `mqtt.conflags` | CONNECT flags byte | CONNECT (message type 1) | Validated integer mask; optional component bits | Hex string or integer; redundant with individual CONNECT flags |
| `mqtt.kalive` | Keep Alive duration | CONNECT (message type 1) | Numeric seconds | Nonnegative; valid zero may differ from missing depending on protocol/version |
| `mqtt.proto_len` | Protocol-name length in bytes | CONNECT (message type 1) | Numeric byte count | Correlated with `mqtt.protoname`; verify units across exporters |
| `mqtt.protoname` | MQTT protocol name | CONNECT (message type 1) | Nominal categorical | Small vocabulary but unseen names require explicit policy |
| `mqtt.ver` | MQTT protocol version | CONNECT (message type 1) | Nominal categorical | Identifier; ordering is not continuous |

Examples of valid connection-related values include:

- `mqtt.ver`: 3 or 5 for MQTT 3.1.1 and MQTT 5.0 respectively.
- `mqtt.conack.val`: 0 for successful connection, other values for authentication failure, identifier rejected, server unavailable, bad username/password, or not authorized.
- `mqtt.conflag.cleansess`: true or false.
- `mqtt.conflag.willflag`: true when CONNECT includes Will properties.
- `mqtt.kalive`: 0 or a positive number representing seconds.

These fields enable detection of connection anomalies such as unexpected protocol versions, unusual Keep Alive values, excessive failed CONNACK codes, or malformed CONNECT flags.

**Section sources**
- [feature_design.json:54-184](file://feature_design.json#L54-L184)
- [feature_design.json:543-569](file://feature_design.json#L543-L569)
- [feature_design.json:570-581](file://feature_design.json#L570-L581)

### Message Control Features
Message control features describe MQTT control-packet headers, duplication behavior, quality of service, retention, and payload identifiers.

| Field | Semantic Meaning | Expected Applicability | Recommended Representation | Known Values and Constraints |
|---|---|---|---|---|
| `mqtt.dupflag` | Duplicate delivery indicator | Packet-dependent; observed mainly on PUBLISH | Boolean | Not applicable outside defined packets; empty is not false |
| `mqtt.hdrflags` | MQTT fixed-header flags byte | Decoded MQTT control packets | Validated mask plus packet-type-aware bits | Hex string or integer; meaning depends on message type |
| `mqtt.msgtype` | MQTT control-packet type | All decoded MQTT control packets | Nominal categorical | Valid range 1–15; missing is not a valid type |
| `mqtt.qos` | Quality of Service level | Primarily PUBLISH; validate per protocol version | Discrete categorical code | Bounded protocol level; spacing is not continuous |
| `mqtt.retain` | Retained message indicator | Primarily PUBLISH | Boolean | Missing does not mean false |
| `mqtt.msgid` | Message identifier for request/response correlation | PUBACK, PUBREC, SUBSCRIBE, SUBACK, selected PUBLISH | Investigate as bounded identifier or transaction-aware indicator | Not continuous magnitude; session-local and sequential values need caution |

Valid MQTT message type codes include:

| Code | Name | Purpose |
|---|---|---|
| 1 | CONNECT | Client requests connection to broker |
| 2 | CONNACK | Broker acknowledges CONNECT |
| 3 | PUBLISH | Publish a message |
| 4 | PUBACK | Acknowledge QoS 1 publish |
| 5 | PUBREC | Received QoS 1 publish |
| 6 | PUBREL | Release QoS 1 publish |
| 7 | PUBCOMP | Complete QoS 1 publish |
| 8 | SUBSCRIBE | Client subscribes to topics |
| 9 | SUBACK | Broker acknowledges subscription |
| 10 | UNSUBSCRIBE | Client unsubscribes from topics |
| 11 | UNSUBACK | Broker acknowledges unsubscribe |
| 12 | PINGREQ | Ping request |
| 13 | PINGRESP | Ping response |
| 14 | DISCONNECT | Client disconnects |
| 15 | AUTH | Authentication exchange (MQTT 5.0) |

Valid QoS levels include:

| Level | Meaning |
|---|---|
| 0 | At most once delivery |
| 1 | At least once delivery |
| 2 | Exactly once delivery |

Header flags and DUP/RETAIN semantics should be interpreted together with `mqtt.msgtype`. For example, DUP is meaningful for certain QoS flows, and RETAIN is meaningful for PUBLISH messages.

These fields help classify malformed packets, unexpected message types, invalid QoS combinations, inconsistent header flags, and abnormal duplication or retention behavior.

**Section sources**
- [feature_design.json:186-305](file://feature_design.json#L186-L305)
- [feature_design.json:582-651](file://feature_design.json#L582-L651)
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)

### Payload Features
Payload features capture application-layer content and size information for MQTT messages.

| Field | Semantic Meaning | Expected Applicability | Recommended Representation | Known Values and Constraints |
|---|---|---|---|---|
| `mqtt.msg` | Application payload bytes | Primarily PUBLISH; source has small exceptions | Original payload retained separately; new models should use byte-derived summaries | High cardinality; historical strings do not prove exact exporter encoding |
| `mqtt.msgid` | Message identifier | Selected PUBLISH and other control packets | Bounded identifier or transaction-aware indicators | Not continuous magnitude; avoid treating as physical measurement |
| `mqtt.len` | MQTT Remaining Length | Decoded MQTT control packets | Nonnegative numeric byte count | Distinct from `tcp.len` and payload length |
| `mqtt.proto_len` | Protocol-name length | CONNECT (message type 1) | Numeric byte count | Verify units and correlation with `mqtt.protoname` |

Recommended payload-derived features include:

- `mqtt_payload_length_bytes`: Number of payload bytes.
- `mqtt_payload_printable_ratio`: Fraction of printable bytes.
- `mqtt_payload_byte_diversity`: Count or proportion of distinct byte values.
- `mqtt_payload_byte_entropy`: Shannon entropy of byte distribution.
- `mqtt_payload_text_binary_indicators`: Boolean indicators such as UTF-8 decodability or control-byte presence.

Example payload representations include:

- A short text payload such as a JSON metric string.
- A binary payload such as encoded telemetry or sensor data.
- An empty payload for control-like PUBLISH messages.
- A high-entropy payload that may indicate encryption or compressed data.

Payload features are especially useful for detecting malformed payloads, oversized messages, unusually random content, or payloads inconsistent with the declared message type.

**Section sources**
- [feature_design.json:219-272](file://feature_design.json#L219-L272)
- [feature_design.json:454-508](file://feature_design.json#L454-L508)
- [generate_and_verify.py:141-167](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/generate_and_verify.py#L141-L167)
- [byte_calculations.txt:49-87](file://experiments/phase_3b_golden_fixtures/fixtures/FIX-01_normal_connect_publish/byte_calculations.txt#L49-L87)

### Will Message Features
Will message features describe the Last Will and Testament properties configured during CONNECT. In the available training sources, all four will-related columns are null, so the baseline does not demonstrate learned distributions over real Will payloads.

| Field | Semantic Meaning | Expected Applicability | Recommended Representation | Known Values and Constraints |
|---|---|---|---|---|
| `mqtt.willmsg` | Will message payload | CONNECT when Will is present | Investigate extraction; if retained, use byte summaries rather than exact strings | No non-null training values; high cardinality |
| `mqtt.willmsg_len` | Will message length | CONNECT when Will is present | Numeric byte length | No non-null training values |
| `mqtt.willtopic` | Will topic name | CONNECT when Will is present | Investigate whether to use topic category or derive topic properties | No non-null training values; high cardinality |
| `mqtt.willtopic_len` | Will topic length | CONNECT when Will is present | Numeric byte length | No non-null training values |

Applicability of will fields is conditional on `mqtt.conflag.willflag`. When Will is absent, these fields should be marked not-applicable rather than zero or false.

**Section sources**
- [feature_design.json:340-382](file://feature_design.json#L340-L382)
- [feature_design.json:543-569](file://feature_design.json#L543-L569)

### Mixed Input Types and Known-Value Constraints
The current extraction pipeline reads TShark output as strings, preserving both numeric and hexadecimal representations. This creates mixed input types across the feature vector:

- Some fields are naturally numeric, such as `mqtt.len`, `mqtt.kalive`, `mqtt.proto_len`, and `mqtt.ver`.
- Some fields are hexadecimal masks, such as `mqtt.conack.flags`, `mqtt.conflags`, and `mqtt.hdrflags`.
- Some fields are Boolean-like flags, such as `mqtt.dupflag`, `mqtt.retain`, and CONNECT/CONNACK flag bits.
- Some fields are nominal categories, such as `mqtt.msgtype`, `mqtt.qos`, `mqtt.sub.qos`, `mqtt.suback.qos`, and `mqtt.protoname`.
- Some fields are high-cardinality strings, such as `mqtt.msg`, `mqtt.willmsg`, and `mqtt.willtopic`.

The frozen preprocessing pipeline fills missing values with zero and then performs exact category membership. Unknown categories fail explicitly because the baseline has no fallback for unseen values.

```mermaid
flowchart TD
Start(["Extracted CSV Row"]) --> TypeCheck["Determine Field Type"]
TypeCheck --> NumericField{"Numeric Field?"}
NumericField --> |Yes| NumericParse["Parse as Numeric"]
NumericField --> |No| CategoryField{"Category Field?"}
CategoryField --> |Yes| CategoryCheck["Check Frozen Vocabulary"]
CategoryField --> |No| StringField{"String Field?"}
StringField --> |Hex Mask| HexNormalize["Normalize Hex Mask to Integer"]
StringField --> |Boolean Flag| BoolParse["Parse Boolean Flag"]
StringField --> |High Cardinality| Summary["Derive Byte Summaries"]
NumericParse --> Encode["Encode for Model"]
CategoryCheck --> Encode
HexNormalize --> Encode
BoolParse --> Encode
Summary --> Encode
Encode --> End(["Feature Vector"])
```

**Diagram sources**
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [preprocessing.py:43-60](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L43-L60)
- [feature_design.json:419-508](file://feature_design.json#L419-L508)

Known-value constraints apply to low-cardinality fields:

- `mqtt.msgtype`: Valid MQTT control-packet codes between 1 and 15.
- `mqtt.qos`: Valid QoS levels 0, 1, or 2.
- `mqtt.ver`: Supported MQTT protocol versions, typically 3 or 5.
- `mqtt.conack.val`: Defined CONNACK return codes.
- `mqtt.suback.qos`: Defined SUBACK granted-QoS/result codes.
- Header flag masks: Valid bit combinations for the given message type.

**Section sources**
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [feature_validator.py:277-306](file://src/feature_validator.py#L277-L306)
- [preprocessing.py:28-35](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L28-L35)
- [feature_design.json:510-541](file://feature_design.json#L510-L541)

### Attack Pattern Classification Signals
The 30 MQTT features enable classification of several attack patterns:

| Attack Pattern | Relevant Features | Detection Signal |
|---|---|---|
| Denial-of-service | `mqtt.msgtype`, `mqtt.len`, `mqtt.qos`, `mqtt.retain`, `mqtt.dupflag`, `tcp.time_delta`, `tcp.len` | Excessive control packets, abnormal lengths, repeated duplicates, or bursty timing |
| Flood | `mqtt.msgtype`, `mqtt.msg`, `mqtt.len`, `mqtt.qos`, `mqtt.retain`, `tcp.time_delta` | High-frequency PUBLISH messages, large payloads, or rapid inter-frame intervals |
| Malformed messages | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.qos`, `mqtt.retain`, `mqtt.dupflag`, `mqtt.len`, `mqtt.proto_len`, `mqtt.protoname` | Invalid message types, inconsistent header flags, out-of-range values, or malformed CONNECT/PUBLISH structures |
| Slow or idle abuse | `mqtt.kalive`, `mqtt.dupflag`, `mqtt.qos`, `mqtt.retain`, `tcp.time_delta` | Unusual keep-alive behavior, stale connections, or abnormal pacing |
| Brute-force or credential probing | `mqtt.conflag.uname`, `mqtt.conflag.passwd`, `mqtt.conack.val`, `mqtt.ver` | Repeated CONNECT attempts with varying credentials and failing CONNACK codes |

The dataset manifest includes classes such as legitimate, slowite, dos, malformed, flood, and bruteforce, indicating that the model is intended to distinguish normal MQTT traffic from several adversarial behaviors.

**Section sources**
- [preprocessing.py:18-25](file://models/rf_baseline_seed7/20261015_151127/preprocessing.py#L18-L25)
- [feature_design.json:653-676](file://feature_design.json#L653-L676)

## Dependency Analysis
The MQTT feature dependencies can be grouped by protocol layer and packet type.

```mermaid
graph TB
subgraph "TCP Layer"
TCP_FLAGS["tcp.flags"]
TCP_DELTA["tcp.time_delta"]
TCP_LEN["tcp.len"]
end
subgraph "MQTT Control Plane"
MSGTYPE["mqtt.msgtype"]
HDRFLAGS["mqtt.hdrflags"]
LEN["mqtt.len"]
VER["mqtt.ver"]
PROTONAME["mqtt.protoname"]
PROTOLEN["mqtt.proto_len"]
KALIVE["mqtt.kalive"]
end
subgraph "CONNECT Fields"
CONFLAGS["mqtt.conflags"]
CLEANSESS["mqtt.conflag.cleansess"]
PASSWD["mqtt.conflag.passwd"]
WILLFLAG["mqtt.conflag.willflag"]
WILLQOS["mqtt.conflag.qos"]
WILLRETAIN["mqtt.conflag.retain"]
UNAME["mqtt.conflag.uname"]
WILLMSG["mqtt.willmsg"]
WILLTOPIC["mqtt.willtopic"]
end
subgraph "CONNACK Fields"
CONACKFLAGS["mqtt.conack.flags"]
CONACKVAL["mqtt.conack.val"]
end
subgraph "PUBLISH Fields"
DUP["mqtt.dupflag"]
QOS["mqtt.qos"]
RETAIN["mqtt.retain"]
MSGID["mqtt.msgid"]
MSG["mqtt.msg"]
end
subgraph "Subscription Fields"
SUBQOS["mqtt.sub.qos"]
SUBACKQOS["mqtt.suback.qos"]
end
TCP_FLAGS --> MSGTYPE
TCP_DELTA --> MSGTYPE
TCP_LEN --> MSGTYPE
MSGTYPE --> HDRFLAGS
MSGTYPE --> LEN
MSGTYPE --> CONFLAGS
CONFLAGS --> CLEANSESS
CONFLAGS --> PASSWD
CONFLAGS --> WILLFLAG
CONFLAGS --> WILLQOS
CONFLAGS --> WILLRETAIN
CONFLAGS --> UNAME
WILLFLAG --> WILLMSG
WILLFLAG --> WILLTOPIC
MSGTYPE --> CONACKFLAGS
MSGTYPE --> CONACKVAL
MSGTYPE --> DUP
MSGTYPE --> QOS
MSGTYPE --> RETAIN
MSGTYPE --> MSGID
MSGTYPE --> MSG
MSGTYPE --> SUBQOS
MSGTYPE --> SUBACKQOS
```

**Diagram sources**
- [feature_design.json:542-651](file://feature_design.json#L542-L651)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)

**Section sources**
- [feature_design.json:542-651](file://feature_design.json#L542-L651)
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)

## Performance Considerations
- The extraction pipeline reads TShark output as strings and preserves empty strings instead of converting them to NaN, which helps retain missingness information but requires downstream parsing.
- The frozen preprocessing fills missing values with zero before exact category encoding, making it sensitive to unseen categories.
- High-cardinality payload fields such as `mqtt.msg`, `mqtt.willmsg`, and `mqtt.willtopic` are unsuitable for exact-string modeling in production without summarization.
- Timing fields such as `tcp.time_delta` have many distinct values and benefit from numeric transforms and causal window statistics rather than exact categories.
- Header flag masks should be normalized to integer masks and documented bit indicators to avoid brittle hex-string categories.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide
Common issues and their resolution paths include:

| Issue | Symptom | Resolution |
|---|---|---|
| Missing columns | Validation reports missing or extra columns | Ensure TShark extracts exactly the 33 expected fields in the correct order |
| Unseen categories | FrozenCategoryEncoder raises an error for unknown values | Normalize hex masks, convert to appropriate numeric/Boolean types, or expand vocabulary with justified training evidence |
| Invalid numeric ranges | Warnings for out-of-range `mqtt.msgtype`, `mqtt.qos`, `mqtt.ver`, `mqtt.kalive`, or `tcp.len` | Validate TShark dissector configuration and capture metadata |
| Empty DataFrame | No MQTT packets found | Confirm display filter, decode-as mapping, and PCAP contents |
| Will fields always null | No Will message/topic values in training data | Investigate capture generation; treat will fields as conditional on `willflag` |
| Mixed hex and numeric masks | Exact-string mismatch for equivalent flag masks | Normalize to integer masks and derive documented bits |

**Section sources**
- [feature_extractor.py:166-271](file://src/feature_extractor.py#L166-L271)
- [feature_validator.py:144-211](file://src/feature_validator.py#L144-L211)
- [feature_validator.py:228-348](file://src/feature_validator.py#L228-L348)
- [feature_design.json:510-541](file://feature_design.json#L510-L541)

## Conclusion
The 30 MQTT-related fields in the MQTTGuard feature vector provide a structured view of MQTT connection setup, control-plane signaling, publish behavior, and optional will configuration. The current implementation relies on exact category encoding and mixed string/numeric inputs, which limits robustness for unseen values. The Phase 3A design recommends normalized numeric masks, Boolean flags, nominal categories, and byte-derived payload summaries while preserving explicit missingness states. These specifications enable reliable classification of legitimate MQTT traffic and adversarial patterns such as denial-of-service, flooding, malformed messages, brute-force attempts, and slow or idle abuse.

[No sources needed since this section summarizes without analyzing specific files]