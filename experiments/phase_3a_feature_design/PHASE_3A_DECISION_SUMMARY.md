# Phase 3A: Feature Representation Decision Summary

## 1. Purpose

This document records an analysis-only design for a future MQTTGuard feature
representation. It does not implement preprocessing, run predictions, retrain
the model, or alter the saved baseline. The baseline schema, model, frozen
vocabularies, API, extractor, datasets and artifacts remain unchanged.

The ordered feature list comes from
`models/rf_baseline_seed7/20261015_151127/features.json`. Training behavior and
recorded source dtypes were checked against that model's `preprocessing.py`,
`train_rf.py` and `dataset_manifest.json`. Representation/missingness evidence
comes from the Phase 2C probe, Phase 2D report, and current extractor and
validator documentation.

No separate Phase 3A investigation report file was found in the project
workspace. The decisions here use the completed investigation recorded in the
preceding project conversation together with those source artifacts. The
machine-readable decisions and derived-feature proposals are in
`feature_design.json`.

## 2. Findings

- The baseline treats all 33 columns as exact categorical values. Training
  reads the selected columns, calls `fillna(0)`, converts columns to pandas
  categories and freezes the resulting global vocabularies. Inference rejects
  values outside those vocabularies.
- Manifest dtypes are recorded after `fillna(0)` and before category encoding;
  they are not a separate record of raw CSV parser types. `mqtt.msg` is
  `object` for payload-bearing sources and `float64` in `slowite`, which has
  no non-null payload values.
- `tcp.time_delta` has 23,393 saved categories. TShark documents it as a
  previous-frame delta within the same TCP stream. Many values from the
  independent PCAP were outside the exact vocabulary; no justified rounding
  rule was established.
- Blank source CSV cells become pandas nulls and training fills them with
  numeric zero. The current extractor preserves empty strings. The source has
  4,469,419 missing `mqtt.msgtype` cells; Test B included 49 TCP records with
  no decoded message type.
- The source has 49,961 distinct non-null `mqtt.msg` values and 49,962 saved
  categories, including numeric zero from training fill. New payloads were
  unseen in the Phase 2C capture test. Exact payload matching is a
  generalization risk.
- Phase 2C verified integer equivalence for observed hexadecimal formatting
  variants. That supports strict parsing and canonicalization in a future
  pipeline, not arbitrary conversion of malformed or semantically different
  values.
- The available MQTTset PCAPs and exact historical export settings were not
  located. Therefore equivalence of timing, source payload rendering and
  every blank field cannot be established against the original packets.

## 3. Decisions for all original features

The type column is the manifest dtype after training fill and before category
encoding. All recommendation rows below are proposals for a new model version,
not changes to the frozen baseline.

| Feature | Original data type | Recommended future representation | Missing/applicability decision | Rationale and key risk |
|---|---|---|---|---|
| `tcp.flags` | object | Strictly parsed TCP flag mask and documented Boolean bits | TCP record; retain unavailable/invalid status separately from zero | Observed padded and short hex forms can represent the same integer. Exact hex categories are brittle; verify protocol bit definitions. |
| `tcp.time_delta` | float64 | Unrounded numeric seconds; compare a train-fitted signed transform and causal window summaries | Requires prior-frame context in the same TCP stream; missing/unavailable is not zero | Exact vocabulary has 23,393 values and independent capture values often do not match. Do not round or invent thresholds. |
| `tcp.len` | int64 | Numeric byte count | A valid zero is distinct from missing | Length is a numeric quantity; new lengths should remain valid. Do not confuse it with MQTT length or payload length. |
| `mqtt.conack.flags` | object | Strict integer mask and documented CONNACK flag bits | CONNACK only; retain decode status | Hex formatting variants were shown integer-equivalent in the probe. It overlaps with component fields. |
| `mqtt.conack.flags.reserved` | float64 | Boolean | CONNACK only; absent elsewhere is not false | Bit semantics support Boolean representation. Baseline had one saved category; true may be unseen there. |
| `mqtt.conack.flags.sp` | float64 | Boolean Session Present bit | CONNACK only; distinguish inapplicable from undecoded | Boolean semantics; validate packet and protocol version. |
| `mqtt.conack.val` | float64 | Nominal categorical result code | CONNACK only; valid zero differs from missing | Finite protocol code, not a continuous measurement; future codes may be unseen. |
| `mqtt.conflag.cleansess` | float64 | Boolean | CONNECT only; distinguish missing from false | Binary CONNECT option; validate interpretation across MQTT versions. |
| `mqtt.conflag.passwd` | float64 | Boolean password-present indicator | CONNECT only | It indicates presence, not the credential itself. Do not infer authentication outcome or collect password contents. |
| `mqtt.conflag.qos` | float64 | Discrete Will QoS protocol code | CONNECT with relevant Will settings | Bounded protocol value; validate relationship to `willflag` and version. |
| `mqtt.conflag.reserved` | float64 | Boolean reserved-bit indicator | CONNECT only; invalid state must not be coerced to false | Bit-valued feature; baseline observed only a single category. |
| `mqtt.conflag.retain` | float64 | Boolean Will Retain indicator | CONNECT with relevant Will settings | Boolean semantics; check consistency with `willflag`. |
| `mqtt.conflag.uname` | float64 | Boolean username-present indicator | CONNECT only | Indicates presence, not username value; do not infer authentication outcome. |
| `mqtt.conflag.willflag` | float64 | Boolean Will-present indicator | CONNECT only | Can determine Will-field applicability; retain decode status separately. |
| `mqtt.conflags` | object | Strict integer mask and documented CONNECT flag bits | CONNECT only | Hex variants were shown equivalent; this overlaps with the separate CONNECT flag fields. |
| `mqtt.dupflag` | float64 | Boolean when defined for the decoded packet | Packet-dependent; empty is not false | Source observations were mostly PUBLISH with a small PINGREQ exception; confirm version/dissector semantics. |
| `mqtt.hdrflags` | object | Validated integer mask and packet-type-aware bits | Decoded MQTT only; TCP without MQTT decode is unknown, not zero | Hex normalization handles formatting, but bit meanings depend on packet type. |
| `mqtt.kalive` | float64 | Numeric seconds | CONNECT only; valid zero, if permitted, differs from absent | Duration should support unseen values numerically; verify units and version semantics. |
| `mqtt.len` | float64 | Numeric MQTT Remaining Length in bytes | Decoded MQTT only; separate valid zero from unavailable | New lengths should generalize numerically; do not confuse with TCP or payload length. |
| `mqtt.msg` | object in payload sources; float64 in `slowite` after fill | Preserve original bytes for research; derive payload summaries in a new model | Primarily PUBLISH; distinguish zero-byte payload, not-applicable, missing, undecoded and encrypted | 49,961 distinct source payloads and exact matching create high novelty risk. Source hex-like strings do not prove historical byte-export semantics. |
| `mqtt.msgid` | float64 | Further investigate; consider bounded protocol identifier or transaction-aware indicators, not raw numeric magnitude | Packet/QoS-dependent | Source shows selected packet types and PUBLISH records. Session-local IDs may leak capture/order patterns. |
| `mqtt.msgtype` | float64 | Nominal categorical control-packet code | All decoded MQTT packets; absent type is not a valid code | Missing source values are numerous; blank may be TCP-only or decode failure. Future/reserved types need explicit handling. |
| `mqtt.proto_len` | float64 | Numeric byte length | CONNECT only | Length is numeric and may generalize; likely redundant with `mqtt.protoname`. |
| `mqtt.protoname` | object | Nominal categorical protocol name with explicit unknown policy | CONNECT only; distinguish absent from decode failure | Names are identifiers; never map an unseen name to a known one. |
| `mqtt.qos` | float64 | Discrete categorical protocol code; compare ordinal treatment only by ablation | Packet-dependent; absent is not QoS 0 | Bounded protocol code does not automatically have continuous numeric distance. |
| `mqtt.retain` | float64 | Boolean | Packet-dependent; absent is not false | Parse only recognized Boolean values and validate field applicability. |
| `mqtt.sub.qos` | float64 | Discrete requested QoS code | SUBSCRIBE only | Source shows only one non-null value category; verify coverage and repeated-field export behavior. |
| `mqtt.suback.qos` | float64 | Categorical grant/result code | SUBACK only | Protocol outcome categories; source has limited values and repeated-item semantics need verification. |
| `mqtt.ver` | float64 | Nominal categorical version code | CONNECT only | Version is an identifier, not continuous magnitude; future versions may be unseen. |
| `mqtt.willmsg` | float64 after fill; no non-null source values | Investigate; if supported, summarize bytes rather than exact strings | CONNECT with Will present; otherwise not applicable; distinguish applicable-but-missing and decode failure | Available training CSVs provide no non-null Will-message examples; baseline does not demonstrate learned support for values. |
| `mqtt.willmsg_len` | float64 after fill; no non-null source values | Investigate; if supported, numeric byte length | CONNECT with Will present | Numeric semantics are plausible, but no non-null training examples establish utility or behavior. |
| `mqtt.willtopic` | float64 after fill; no non-null source values | Investigate; consider topic properties rather than exact category | CONNECT with Will present | No non-null training examples; topic values can be high-cardinality. |
| `mqtt.willtopic_len` | float64 after fill; no non-null source values | Investigate; if supported, numeric byte length | CONNECT with Will present | Numeric semantics are plausible, but training has no non-null values. |

## 4. Missing and unavailable MQTT fields

The design must preserve these distinct states:

1. **Present:** decoded field with a valid value.
2. **Valid zero:** decoded value is actually numeric or Boolean zero.
3. **Not applicable:** decoded packet type does not define/use the field.
4. **Applicable but missing:** field should be present, but extraction returned none.
5. **Could not decode:** evidence indicates the packet/field could not be decoded.
6. **Unknown:** available evidence cannot identify why the value is blank.

Do not treat all blanks as zero, false, an empty payload, or a new category.
The existing training `fillna(0)` behavior is a baseline fact, not proof that
every blank has zero semantics. A future record should carry packet type,
applicability and decode status alongside the value, where available.

Observed/documented packet applicability:

| Packet/record | Fields expected when decoded |
|---|---|
| CONNECT (1) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, CONNECT flag fields, `mqtt.kalive`, `mqtt.proto_len`, `mqtt.protoname`, `mqtt.ver`; Will fields conditionally when Will is present |
| CONNACK (2) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.conack.flags`, component bits, `mqtt.conack.val` |
| PUBLISH (3) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msg`, `mqtt.qos`, `mqtt.dupflag`, `mqtt.retain`; `mqtt.msgid` when applicable |
| SUBSCRIBE (8) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msgid`, `mqtt.sub.qos` |
| SUBACK (9) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len`, `mqtt.msgid`, `mqtt.suback.qos` |
| PINGREQ / PINGRESP (12/13) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` |
| DISCONNECT (14) | `mqtt.msgtype`, `mqtt.hdrflags`, `mqtt.len` |
| TCP without decoded MQTT | TCP fields may be present; MQTT applicability is unknown until non-MQTT traffic and decode failure are distinguished |

This is an applicability guide, not proof that every row in the training
CSVs was decoded correctly. Phase 2D observed rare source presence of
`mqtt.dupflag`, `mqtt.msg` and `mqtt.qos` on PINGREQ rows; do not turn an
observational pattern into a universal protocol rule. All four `mqtt.will*`
columns were empty in the available training sources; why is unresolved.

## 5. TCP timing decisions

The preferred first comparison for a future model is unrounded numeric
`tcp.time_delta`. Also test a monotonic signed transform (for example
`asinh(delta / scale)`) whose scale is fitted on training folds only. This
preserves more information than rounding and can compress a skewed
distribution, but may not improve a tree model.

Add a small, predeclared set of per-stream trailing statistics only if they
are operationally useful: candidate examples are trailing median, spread and
rate. Compute these from current and prior packets only, define warm-up/reset
behavior, and do not cross stream or train/test group boundaries. Never include
future packets or labels. This makes the design suitable for streaming while
requiring explicit per-stream state and leakage tests.

The raw, transformed and combined variants should be compared by ablation.
Do not invent a fixed threshold or round to the baseline vocabulary. Original
PCAPs plus the historical extraction configuration are still required to
establish whether an exact export transformation existed.

The JSON proposal names these three timing candidates:
`tcp_timing_raw_seconds` (unrounded stream delta),
`tcp_timing_signed_transform` (train-fitted monotonic signed transform), and
`tcp_timing_causal_window_statistics` (prior-packet summaries within one
stream). These are design proposals, not implemented or evaluated features.

## 5. TCP and MQTT flag-derived proposals

`tcp_flag_bits` is a candidate Boolean vector derived from a strictly parsed
TCP flag mask. `mqtt_flag_masks_and_bits` is a candidate set of validated
integer masks and packet-type-aware MQTT flag bits. Both proposals require
verified protocol definitions and tests for invalid/missing values; component
bits may duplicate the original mask features. They are documented in
`feature_design.json` and are not implemented.

## 6. MQTT payload decisions

Keep the baseline `mqtt.msg` untouched. In a separate model experiment,
compare byte-derived summaries:

| Candidate | Captures | Generalization and limitations |
|---|---|---|
| Payload byte length | Message size | Generalizes to unseen content as numeric data; does not capture content. |
| Printable-byte ratio | Text-likeness | Cheap and content-agnostic; printable does not mean valid text or safe content. |
| Distinct-byte count/proportion | Byte variety | Generalizes, but loses byte order and meaning. |
| Byte entropy | Byte-distribution complexity | Generalizes to new payloads, but is unstable for short messages and not unique to content. |
| UTF-8/control-byte indicators | Encoding/text properties | Useful as simple flags, but “binary” is not a threat label and undecodable must differ from unavailable. |

Define byte boundaries, TCP reassembly, multiple MQTT messages per segment,
empty payload semantics and encrypted traffic behavior before implementation.
The source's hex-like values alone do not prove that the historical export
used exactly the same payload-byte rendering as current TShark.

The five named payload candidates are `mqtt_payload_length_bytes`,
`mqtt_payload_printable_ratio`, `mqtt_payload_byte_diversity`,
`mqtt_payload_byte_entropy`, and `mqtt_payload_text_binary_indicators`.
Their definitions and missingness limitations are recorded in
`feature_design.json`; none has been implemented or evaluated.

## 7. Future preprocessing and evaluation

- Use numeric types for measured lengths and timing; use strict Boolean
  parsers for flags; use nominal categories for protocol identifiers/codes
  unless an ordinal alternative is explicitly tested.
- Fit transforms, vocabularies and any imputation on training groups only.
  Keep missing/applicability/decode statuses explicit and define an
  observable unknown-category/rejection policy.
- Compare class weighting and other imbalance methods only within training
  folds. The baseline is imbalanced and reports 99.68% accuracy but 77.64%
  macro F1 and 71.18% balanced accuracy; high accuracy alone is insufficient.
- Split by independent capture/session, device/broker or attack campaign when
  identifiers permit. Keep packets and derived windows from one group
  together; consider a later-time holdout. Document classes without enough
  independent groups.
- Report macro F1, balanced accuracy, per-class precision and recall, a
  confusion matrix with fixed class order, per-class support, and prediction
  coverage/rejection rate. Report uncertainty at group level when the number
  of independent captures supports it.
- Run feature-family ablations for numeric timing, packet-aware missingness,
  flag masks/bits, and payload summaries. Compare to the unchanged baseline
  without overwriting its artifacts.

These are recommended evaluation practices, not results from an experiment
performed in Phase 3A.

## 8. Limitations and unresolved questions

- Original MQTTset PCAPs, exact TShark version, filters, decode-as settings,
  field-export options and timestamp precision were not found. Same-packet
  comparison is therefore unavailable.
- A blank field cannot always be attributed to not-applicable, malformed,
  undecoded, encrypted or omitted by export from CSV alone.
- The source provides no non-null values for the four Will fields; real
  training support for those values is unknown.
- MQTT field applicability exceptions and repeated-field aggregation may vary
  by packet type, protocol version, dissector and export configuration.
- The correct payload boundaries for multiple MQTT messages in one TCP
  segment, reassembly behavior and TLS visibility need specification.
- Availability of independent capture/session identifiers and adequate
  minority-class capture groups has not been established.

## 9. Conditions before Phase 3B

Before any Phase 3B training or implementation:

1. Obtain original PCAPs/export settings where possible, or explicitly accept
   the remaining compatibility uncertainty.
2. Approve a feature contract covering units, valid ranges, mask parsing,
   packet applicability, payload byte boundaries and all missing/decode
   states.
3. Define deterministic derived-feature calculations, including causal
   timing-window rules and tests against future-data/label leakage.
4. Establish a capture/session-aware evaluation split with sufficient
   independent class support, or document why that is not possible.
5. Approve preprocessing, imputation and unknown-value behavior, metrics,
   ablations and comparison to the untouched baseline before training.
6. Authorize Phase 3B separately. Keep its artifacts versioned and separate;
   never overwrite the existing baseline.

## Deliverables

- `C:\MQTTGuard\experiments\phase_3a_feature_design\feature_design.json` —
  structured decisions for all 33
  original features, proposed derived features, missingness states,
  applicability guide, and future evaluation/entry conditions.
- `C:\MQTTGuard\experiments\phase_3a_feature_design\PHASE_3A_DECISION_SUMMARY.md`
  — this decision summary.
