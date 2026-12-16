# MQTTGuard Experimental Feature Contract Design v1

## Status and scope

This document specifies the design of the **draft feature contract** for future MQTTGuard experimental feature extraction. It accompanies the canonical machine-readable specification in `feature_contract.json` (contract ID: `mqttguard.experimental_feature_contract`, schema version `1.0.0-draft`).

This contract is **documentation and schema specification only**:
- No extractor, parser, validator, or preprocessing code is implemented in production code.
- No dataset, baseline model, or saved artifact is altered.
- The 33 original baseline features and their exact ordering remain completely frozen in the compatibility schema.
- The experimental schema remains strictly separated from the baseline schema.

All unresolved protocol semantics, statistical transformations, and decoder behaviors are explicitly designated **TBD** pending empirical evidence, specification audits, and golden test fixtures.

---

## Summary of Corrections Applied

This revision applies essential corrections to ensure protocol fidelity, mathematical rigor, and unambiguous contract semantics:

1. **Disambiguation of TCP vs. MQTT Payload Lengths**:
   - Renamed `tcp_payload_length_bytes` to `tcp_segment_payload_length_bytes` (derived from `tcp.len`).
   - Distinguishes transport-layer TCP segment length from application-layer MQTT message payload length (`mqtt_payload_length_bytes`, derived from `mqtt.msg`).

2. **Neutralization of TCP Time Delta Transformation**:
   - Reviewed `tcp_time_delta_signed_transform`. To avoid inventing an ungrounded transformation formula, the feature is renamed to `tcp_time_delta_transform_candidate`.
   - The transformation formula, scaling parameterization, and output domain are explicitly kept **unresolved (TBD)**. Any future transformation must be fit strictly on training splits.

3. **Illustrative Machine-Readable Output Structure & Dependency-Specific Missingness**:
   - Defined an illustrative JSON output structure where every feature record contains `value`, `status`, and optional `provenance` reference information.
   - Clarified that missingness propagation must be defined individually for each derived feature based on its explicit dependencies. A derived feature may still evaluate to a valid value when one of its source fields is `not_applicable`, provided that source field is not required for that specific calculation.
   - Irrelevant missing or inapplicable source fields must not invalidate an otherwise valid derived feature.
   - If a required input is unavailable, the derived feature reflects the appropriate missingness status (`could_not_decode`, `applicable_but_missing`, `not_applicable`, or `unknown`).
   - The multi-source precedence hierarchy (`could_not_decode > applicable_but_missing > not_applicable > unknown`) is preserved as a reference tie-breaker only when multiple *genuinely required* inputs conflict, but it does not override feature-specific dependency rules.
   - Clarified that this structure is an illustrative design specification and must not be implemented in production code under this task.

4. **Separation of Protocol Validity from Implementation Status Across All 14 Packet Types**:
   - Addressed all 14 standard MQTT control packet types defined by the MQTT specification (types 1 through 14).
   - Separated protocol validity from implementation readiness: the six packet types not observed in the Phase 3A dataset (PUBACK, PUBREC, PUBREL, PUBCOMP, UNSUBSCRIBE, UNSUBACK) are recognized as **valid standard MQTT control packet types**.
   - For these six packet types, the contract explicitly designates:
     - `status: "unsupported"`
     - `verification_status: "unverified_tbd"`
     - `implementation_status: "not_implemented"`
   - Their feature applicability and extraction behavior remain to be verified against pinned specifications and golden test fixtures. All baseline fields remain categorized under `tbd` rather than guessing protocol or dissector semantics.

5. **Elimination of Overlapping Packet Classifications**:
   - Resolved conflicting duplicate classifications where fields appeared under both `applicable` and `conditional`:
     - **CONNECT**: `mqtt.conflag.qos` (Will QoS) and `mqtt.conflag.retain` (Will Retain) were removed from `applicable` and retained solely under `conditional`, as their semantics are strictly conditional on `mqtt.conflag.willflag == 1`.
     - **SUBSCRIBE**: `mqtt.sub.qos` was removed from `conditional` and retained exclusively under `applicable`, since every valid SUBSCRIBE packet requires topic filter QoS.
     - **SUBACK**: `mqtt.suback.qos` was removed from `conditional` and retained exclusively under `applicable`, since every valid SUBACK packet conveys return codes.
     - **PUBLISH**: Legitimate conditionality of `mqtt.msgid` (conditional on `qos > 0`) was preserved without overlap.

6. **Preservation of Baseline 33 Schema**:
   - Verified that all 33 original baseline feature names and definitions remain intact in their exact original order.

7. **Preservation of Missingness States and Privacy Rules**:
   - All six standard missingness states are preserved.
   - Strict privacy safeguards are maintained: no retention of raw application payloads, Will payloads, usernames, passwords, or raw topic names.

---

## Prediction Unit and TCP Stream Reassembly

The atomic prediction unit is **one complete reconstructed MQTT PDU (Protocol Data Unit / Control Packet)**.

The prediction unit is explicitly **not**:
- A raw TCP frame / Ethernet frame
- A single TCP segment
- An entire network capture
- A complete MQTT TCP connection / session

### Reassembly and Cardinality Dynamics
Because TCP is a continuous byte stream, the relationship between TCP segments and MQTT PDUs is M:N:
- **Fragmentation**: A single large MQTT PDU (e.g., a large PUBLISH message) may span multiple TCP segments. The extractor must reassemble the stream and emit exactly one feature record only after the full PDU is reconstructed.
- **Coalescing**: A single TCP segment may contain multiple complete MQTT PDUs (e.g., rapid PINGREQ / PINGRESP or small PUBLISH packets). The extractor must parse framing in stream order and emit one discrete feature record per reconstructed PDU.
- **Partial / Incomplete PDUs**: Incomplete captures, connection truncations, and malformed frames must be reported via explicit provenance and status indicators (`reassembly_status`, `decoder_status`), never silently discarded or treated as zero. Exact timeouts, memory bounds, and partial PDU policies remain **TBD**.

---

## Schema Separation and Compatibility

The contract maintains strict isolation between two separate schemas:

### 1. Compatibility Schema (`mqttset_baseline_33`)
A frozen reference schema preserving the exact 33 feature names and ordering from the baseline MQTTset model:

1. `tcp.flags`
2. `tcp.time_delta`
3. `tcp.len`
4. `mqtt.conack.flags`
5. `mqtt.conack.flags.reserved`
6. `mqtt.conack.flags.sp`
7. `mqtt.conack.val`
8. `mqtt.conflag.cleansess`
9. `mqtt.conflag.passwd`
10. `mqtt.conflag.qos`
11. `mqtt.conflag.reserved`
12. `mqtt.conflag.retain`
13. `mqtt.conflag.uname`
14. `mqtt.conflag.willflag`
15. `mqtt.conflags`
16. `mqtt.dupflag`
17. `mqtt.hdrflags`
18. `mqtt.kalive`
19. `mqtt.len`
20. `mqtt.msg`
21. `mqtt.msgid`
22. `mqtt.msgtype`
23. `mqtt.proto_len`
24. `mqtt.protoname`
25. `mqtt.qos`
26. `mqtt.retain`
27. `mqtt.sub.qos`
28. `mqtt.suback.qos`
29. `mqtt.ver`
30. `mqtt.willmsg`
31. `mqtt.willmsg_len`
32. `mqtt.willtopic`
33. `mqtt.willtopic_len`

**Qualification**: The baseline `source_training_dtype` entries reflect the historical Phase 3A manifest after `fillna(0)` and prior to categorical encoding. They do not represent raw PCAP/TShark exporter types. This draft does not alter the baseline model or authorize in-place modification of baseline records.

### 2. Experimental Schema (`mqttguard_experimental_v1`)
A candidate feature set designed for future experiments. It isolates normalized candidate features, replaces high-risk raw fields with privacy-preserving summaries, and requires explicit missingness pairing.

---

## Missingness States and Propagation Rules

### Six Standard Missingness States

Every feature value is accompanied by exactly one of six mutually exclusive statuses:

| Status | Definition |
|---|---|
| `present` | The field was applicable to the protocol context and decoded to a valid nonzero / non-false value. |
| `valid_zero` | The field was applicable and decoded to a valid numeric zero, empty bitmask `0x00`, or Boolean `false`. |
| `not_applicable` | The field is not defined for the decoded packet type or protocol state (e.g., `mqtt.kalive` outside CONNECT). |
| `applicable_but_missing` | The field is defined for the packet context, but no value was emitted by the decoder; decoder failure has not been established. |
| `could_not_decode` | Evidence establishes that applicable bytes were corrupted, truncated, malformed, or failed decoder dissection. |
| `unknown` | Available evidence is insufficient to determine applicability or why a value is absent. |

**Prohibition**: Missing, inapplicable, or decode-failed fields must never be silently converted to numeric `0`, `false`, or empty string `""`.

### Illustrative Output Structure

In the candidate experimental representation, every feature is emitted as a structured object with `value`, `status`, and optional `provenance`:

```json
{
  "value": 128,
  "status": "present",
  "provenance": {
    "source_fields": ["tcp.len"],
    "contributing_frame_ids": [14],
    "derivation_notes": "Single-frame segment length"
  }
}
```

When a field cannot be evaluated (e.g. status is `not_applicable`, `could_not_decode`, `applicable_but_missing`, or `unknown`), its `value` must be `null`.

### Missingness Status Propagation to Derived Features

Missingness propagation must be defined **individually for each derived feature based on its explicit dependencies**, rather than being governed by an unconditional global precedence:

1. **Dependency-Specific Evaluation**:
   - A derived feature's status depends strictly on the source fields that are actually required for its computation.
   - A derived feature may still evaluate to a valid value (status `present` or `valid_zero`) when one of its listed source fields is `not_applicable` or missing, provided that source field is **not required** for that particular derived calculation.
   - An irrelevant, optional, or conditional source field must **never invalidate** an otherwise valid derived feature (for example, in multi-source composite features such as `mqtt_connect_flags`, where Will flags are `not_applicable` when `willflag == 0`).

2. **Required Input Unavailability**:
   - If any source field that is strictly required to calculate a derived feature is unavailable, the derived feature cannot be computed, its `value` must be `null`, and it must reflect the appropriate missingness status:
     - If a required source field has status `could_not_decode`, the derived feature inherits `could_not_decode`.
     - If a required source field has status `not_applicable`, the derived feature inherits `not_applicable`.
     - If a required source field has status `applicable_but_missing`, the derived feature inherits `applicable_but_missing`.
     - If a required source field has status `unknown`, the derived feature inherits `unknown`.

3. **Valid Zero and Empty Inputs**:
   - If the derived calculation is mathematically well-defined on zero or empty input (e.g., mapping flag bit `0` to Boolean `false`), the derived feature is evaluated, yielding status `valid_zero` (or `present` if the calculation produces a non-zero result).
   - If the derived calculation is mathematically undefined on zero or empty input (such as computing byte entropy over a 0-byte payload), the contract's defined empty-input policy applies (marked as `valid_zero`, `not_applicable`, or unresolved `TBD` pending approved formula). No formulas are invented here.

4. **Reference Precedence Hierarchy for Multiple Required Inputs**:
   - When multiple inputs that are all *strictly required* to evaluate a derived feature exhibit differing non-computable statuses, the tie-breaker precedence order is:
     $$\text{could\_not\_decode} > \text{applicable\_but\_missing} > \text{not\_applicable} > \text{unknown}$$
   - This precedence serves solely as a reference tie-breaker when multiple genuinely required inputs conflict; it must **never override** feature-specific dependency rules or allow an unneeded field to invalidate the feature.

5. **Single-Source Candidate Transforms**:
   For candidate transforms such as `tcp_time_delta_transform_candidate`:
   - If the source is `present`, the transform is evaluated on valid numeric values (status `present`, or `valid_zero` if exactly zero).
   - If the source is `valid_zero`, the transform is evaluated or retains `valid_zero`.
   - If the source is any non-value state (`not_applicable`, `applicable_but_missing`, `could_not_decode`, `unknown`), the transformation is skipped, `value` is `null`, and the source status is directly propagated.

*Note: This structure and propagation logic are contract specifications for design clarity and validation; they are not implemented in production runtime code.*

---

## Packet Applicability Coverage (All 14 MQTT Control Packet Types)

The contract explicitly addresses all 14 standard MQTT control packet types defined in the MQTT 3.1.1 and 5.0 specifications.

### Packet Types and Applicability Classifications

Each packet type classifies all 30 baseline MQTT fields into one of four mutually exclusive categories:
- **Applicable**: The field is defined by protocol specifications and is unconditionally present in valid packets of this type.
- **Conditional**: The field is defined for this packet type only under specific, documented protocol conditions (e.g., Will flag set, QoS > 0).
- **Not Applicable**: The field is defined for other packet types and has no semantic meaning for this packet type.
- **TBD**: Applicability has not been empirically verified against Phase 3A datasets and golden dissector fixtures.

| Type Code | Control Packet | Protocol Validity | Status, Implementation & Verification Status | Applicable Baseline Fields | Conditional Baseline Fields | Not Applicable Baseline Fields | TBD Baseline Fields |
|---|---|---|---|---|---|---|---|
| **1** | **CONNECT** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.conflag.cleansess`, `mqtt.conflag.passwd`, `mqtt.conflag.reserved`, `mqtt.conflag.uname`, `mqtt.conflag.willflag`, `mqtt.conflags`, `mqtt.kalive`, `mqtt.proto_len`, `mqtt.protoname`, `mqtt.ver` (13 fields) | `mqtt.conflag.qos`, `mqtt.conflag.retain`, `mqtt.willmsg`, `mqtt.willmsg_len`, `mqtt.willtopic`, `mqtt.willtopic_len` (6 fields, conditional on `willflag == 1`) | `mqtt.conack.flags`, `mqtt.conack.flags.reserved`, `mqtt.conack.flags.sp`, `mqtt.conack.val`, `mqtt.sub.qos`, `mqtt.suback.qos` (6 fields) | `mqtt.dupflag`, `mqtt.msgid`, `mqtt.qos`, `mqtt.retain`, `mqtt.msg` (5 fields) |
| **2** | **CONNACK** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.conack.flags`, `mqtt.conack.flags.reserved`, `mqtt.conack.flags.sp`, `mqtt.conack.val` (7 fields) | *None* (`[]`) | 17 fields (CONNECT and subscription specific) | `mqtt.dupflag`, `mqtt.msgid`, `mqtt.qos`, `mqtt.retain`, `mqtt.msg`, `mqtt.ver` (6 fields) |
| **3** | **PUBLISH** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msg`, `mqtt.qos`, `mqtt.dupflag`, `mqtt.retain` (7 fields) | `mqtt.msgid` (1 field, conditional on `qos > 0`) | 22 fields | *None* (`[]`) |
| **4** | **PUBACK** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **5** | **PUBREC** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **6** | **PUBREL** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **7** | **PUBCOMP** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **8** | **SUBSCRIBE** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msgid`, `mqtt.sub.qos` (5 fields) | *None* (`[]`) | 23 fields | `mqtt.dupflag`, `mqtt.msg` (2 fields) |
| **9** | **SUBACK** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msgid`, `mqtt.suback.qos` (5 fields) | *None* (`[]`) | 23 fields | `mqtt.dupflag`, `mqtt.msg` (2 fields) |
| **10** | **UNSUBSCRIBE** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **11** | **UNSUBACK** | Standard Valid MQTT Packet | `status: "unsupported"`, `verification_status: "unverified_tbd"`, `implementation_status: "not_implemented"` | *None* (`[]`) | *None* (`[]`) | *None* (`[]`) | All 30 baseline MQTT fields |
| **12** | **PINGREQ** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` (3 fields) | *None* (`[]`) | 25 fields | `mqtt.dupflag`, `mqtt.msg` (2 fields) |
| **13** | **PINGRESP** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` (3 fields) | *None* (`[]`) | 25 fields | `mqtt.dupflag`, `mqtt.msg` (2 fields) |
| **14** | **DISCONNECT** | Standard Valid MQTT Packet | `status: "draft_verified"` | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` (3 fields) | *None* (`[]`) | 25 fields | `mqtt.dupflag`, `mqtt.msg` (2 fields) |

### Protocol Validity and Overlap Corrections Explained

1. **CONNECT Will Flags Overlap**:
   - *Previous state*: `mqtt.conflag.qos` and `mqtt.conflag.retain` appeared simultaneously in `applicable` and `conditional`.
   - *Correction*: Removed from `applicable`; retained exclusively in `conditional`.
   - *Rationale*: MQTT 3.1.1 specification (§3.1.2.5, §3.1.2.6) mandates that Will QoS and Will Retain bits are semantically meaningless (and must be 0) unless `mqtt.conflag.willflag == 1`.
2. **SUBSCRIBE QoS Overlap**:
   - *Previous state*: `mqtt.sub.qos` appeared in both `applicable` and `conditional`.
   - *Correction*: Removed from `conditional`; retained exclusively in `applicable`.
   - *Rationale*: MQTT 3.1.1 specification (§3.8.2) mandates that every valid SUBSCRIBE packet must contain at least one topic filter and requested QoS pair. Subscription list cardinality is handled under repeated-field policy, not basic packet conditionality.
3. **SUBACK QoS Overlap**:
   - *Previous state*: `mqtt.suback.qos` appeared in both `applicable` and `conditional`.
   - *Correction*: Removed from `conditional`; retained exclusively in `applicable`.
   - *Rationale*: MQTT 3.1.1 specification (§3.9.3) mandates that every valid SUBACK packet must return grant / failure codes corresponding to the SUBSCRIBE filters.
4. **Separation of Protocol Validity from Implementation Readiness (PUBACK, PUBREC, PUBREL, PUBCOMP, UNSUBSCRIBE, UNSUBACK)**:
   - *Protocol Validity*: These six packet types are fully valid, standard MQTT control packet types per the OASIS MQTT 3.1.1 and 5.0 standards.
   - *Status & Implementation Readiness*: In MQTTGuard, extraction and parsing support for these packet types is currently unsupported and not implemented (`status: "unsupported"`, `implementation_status: "not_implemented"`).
   - *Verification Status*: Pinned dissector output and feature applicability have not yet been empirically verified against Phase 3A datasets or golden fixtures (`verification_status: "unverified_tbd"`).
   - *Field Categorization*: To avoid guessing protocol semantics or dissector behavior, all 30 baseline MQTT fields remain categorized under `tbd`. Their exact feature applicability and extraction behavior will be formally verified before implementation is authorized.

---

## Experimental Feature Candidates

The experimental schema specifies 29 unique candidate features:

### Transport and Timing Candidates
- `tcp_flag_mask`: Integer bitmask of TCP flags.
- `tcp_flag_bits`: Boolean vector of individual TCP flags.
- `tcp_time_delta_seconds`: Raw numeric inter-frame arrival time in seconds.
- `tcp_time_delta_transform_candidate`: Neutral candidate for non-linear timing transformation; **mathematical definition and scaling parameters remain unresolved (TBD)**.
- `tcp_timing_causal_window_statistics`: Causal, rolling window statistics over past stream timings (no future leakage).
- `tcp_segment_payload_length_bytes`: Exact byte length of the contributing TCP segment payload (`tcp.len`). Distinct from `mqtt_payload_length_bytes`.

### Protocol Header Candidates
- `mqtt_fixed_header_flags`: Decoded fixed-header flags.
- `mqtt_packet_type`: Decoded MQTT control packet code (1–14).
- `mqtt_remaining_length_bytes`: Decoded Remaining Length field from fixed header.
- `mqtt_protocol_name`: Protocol name string category (CONNECT).
- `mqtt_protocol_name_length_bytes`: Length in bytes of protocol name (CONNECT).
- `mqtt_protocol_version`: Protocol version code (CONNECT).
- `mqtt_connect_flags`: Vector and mask of CONNECT flags.
- `mqtt_keep_alive_seconds`: Keep-alive timer interval in seconds (CONNECT).
- `mqtt_conack_flags_mask`: Flags bitmask (CONNACK).
- `mqtt_conack_flag_bits`: Vector of Session Present and reserved flags (CONNACK).
- `mqtt_conack_result_code`: Return / reason code (CONNACK).
- `mqtt_qos_code`: Message QoS level (PUBLISH).
- `mqtt_retain_flag`: Retain flag bit (PUBLISH).
- `mqtt_packet_identifier`: Packet identifier integer (PUBLISH QoS > 0, SUBSCRIBE, SUBACK).
- `mqtt_subscribe_qos_codes`: List / vector of requested QoS codes (SUBSCRIBE).
- `mqtt_suback_result_codes`: List / vector of granted QoS / return codes (SUBACK).
- `mqtt_will_payload_length_bytes`: Byte length of Will payload (CONNECT with Will).
- `mqtt_will_topic_length_bytes`: Byte length of Will topic (CONNECT with Will).

### Privacy-Preserving Payload Summaries
Raw application payloads (`mqtt.msg`), Will payloads (`mqtt.willmsg`), raw topic names (`mqtt.willtopic`), usernames (`mqtt.conflag.uname`), and passwords (`mqtt.conflag.passwd`) are **strictly excluded** from experimental records.

In place of raw payloads, five candidate statistical summaries are defined:
- `mqtt_payload_length_bytes`: Byte length of reconstructed MQTT application payload.
- `mqtt_payload_printable_ratio`: Proportion of printable ASCII/UTF-8 bytes.
- `mqtt_payload_byte_diversity`: Count or ratio of unique byte values across payload.
- `mqtt_payload_byte_entropy`: Shannon entropy over byte frequencies.
- `mqtt_payload_text_binary_indicators`: Boolean indicators for UTF-8 validity vs. binary content.

---

## Provenance and Deterministic Extraction

Every extracted record must include comprehensive provenance tracing to guarantee reproducibility:
- `capture_id` and `capture_sha256`: Cryptographic identity of source PCAP/PCAPNG.
- `tcp_stream_id`: Stream identifier scoped strictly to the capture file.
- `mqtt_message_index`: Sequential index of the reconstructed PDU within its TCP stream.
- `first_contributing_frame`, `last_contributing_frame`, and `contributing_frame_ids`: Direct linkage to raw PCAP frames.
- `first_seen_timestamp` and `completion_timestamp`: Nanosecond/microsecond capture timestamps.
- `reassembly_status` and `decoder_status`: Explicit state machine indicators for reassembly.
- `extractor_version` and `feature_schema_version`: Pinned software build identities.

---

## Unknown Category Policy

- Categorical values not observed during training vocabulary fitting must **never** be silently mapped to a known category or coerced to numeric zero.
- Inference behavior for out-of-vocabulary categories (reject record, explicit `out_of_vocabulary` status token, or trained unknown bucket) is **TBD** and requires formal approval.
- Training category vocabularies must be fitted strictly on designated training splits.

---

## Unresolved Decisions (Explicitly Marked TBD)

Before an experimental feature extractor is implemented, the following architectural and mathematical decisions must be formally approved:

1. **Pinned TShark Build**: Specific TShark release, compilation options, dissection preferences, and command-line arguments.
2. **Per-Feature Valid Domains**: Complete numerical range and validity specifications for all experimental fields.
3. **`tcp_time_delta_transform_candidate` Formula**: Explicit mathematical definition, scaling factors, and domain boundaries (kept unresolved; fit strictly on training splits).
4. **Machine-Readable Output Serialization**: Schema validation tooling and output format (illustrative specification defined; production code implementation blocked).
5. **Empirical Validation of Unsupported / Not-Yet-Implemented Packet Types**: Pinned specification audit and golden test fixtures for the six valid MQTT control packet types whose extraction is unsupported and not implemented (PUBACK, PUBREC, PUBREL, PUBCOMP, UNSUBSCRIBE, UNSUBACK; `status: "unsupported"`, `implementation_status: "not_implemented"`, `verification_status: "unverified_tbd"`) before feature applicability is recognized.
6. **TCP Timing Precision and Attribution**: Rules for attributing multi-segment arrival times to a single reconstructed PDU.
7. **TCP Reassembly Limits**: Exact timeout durations, memory allocation caps, out-of-order reassembly depth, and overlapping segment policies.
8. **High-Cardinality Field Treatment**: Final policy on whether `mqtt.msg` is completely replaced by approved statistical summaries.
9. **Payload Summary Mathematical Formulas**: Exact character sets for printable ratio, log base for Shannon entropy, precision bounds, and explicit edge-case definitions for 0-byte payloads.
10. **Repeated Field Cardinality**: Cardinality representation for multi-topic SUBSCRIBE and multi-return-code SUBACK packets.
11. **Unknown Category Inference Handling**: Policy for handling out-of-vocabulary categories during model evaluation.
12. **Provenance Group Identifiers**: Generation mechanisms for capture session and attack run IDs.
13. **Live Capture Transport**: Dissection and reassembly semantics for live network monitoring vs. static PCAP ingestion.

---

## Non-Implementation and Scope Boundaries

This document and `feature_contract.json` represent design specifications only. The following strict restrictions were observed:
- No Python source code was created or modified.
- Existing feature extractors and validators were not altered.
- Datasets, preprocessing scripts, models, and artifacts were not modified.
- No model training, evaluation, or inference was executed.
- FastAPI backend and React dashboard components remain untouched.
