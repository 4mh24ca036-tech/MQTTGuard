# Phase 3B Implementation Plan

## Purpose and scope

This plan assesses the current MQTTGuard implementation and sets a
dependency-aware path for experimental feature extraction, model development,
API integration, live monitoring, dashboard work, and dataset improvement.
It is a read-only assessment. It does not claim that unresolved design work
has been completed and does not authorize changes to the saved baseline.

## A. Executive summary and current implementation status

| Area | Current status | Assessment |
|---|---|---|
| Offline feature extraction | Prototype exists | `src/feature_extractor.py` invokes TShark and defines 33 baseline feature names in the model's order. It defaults to a TShark `mqtt` display filter. Its presence does not establish parity with the historical CSV export or deterministic semantics for fragmented/multiple MQTT messages. |
| Feature validation | Prototype exists | `src/feature_validator.py` checks the expected columns and can load saved category vocabularies from `preprocessing.joblib`. Its expected feature list is separately hardcoded. Compatibility validation is not a feature representation strategy for a future model. |
| PCAP extraction command | Exists | `src/extract_pcap.py` is present. Exact output contract, failure behavior and interaction with the extractor require targeted tests before reuse for experiments. |
| Feature design | Completed design artifact | Phase 3A JSON and decision summary exist. They provide a design baseline, not a fully executable extraction contract; formulas, units and some packet applicability rules still require precise specification. |
| Capture/group provenance | Unresolved | Phase 3B reports establish important limitations, including only one observed flood TCP stream and an unexplained legitimate CSV/PCAP row discrepancy. They do not establish independent capture/session groups for all classes. |
| Tests and fixtures | Some unit tests exist | `tests/test_feature_extractor.py` and `tests/test_feature_validator.py` are present. Their existence does not establish correctness or coverage for real PCAPs, stream reassembly, multiple PDUs, deterministic output, or live traffic. No test suite was run for this assessment. |
| FastAPI integration | Existing baseline integration | `backend/main.py` and `backend/model.py` exist and serve the preserved model. Experimental endpoints and live ingestion must be separately versioned and must not silently alter baseline behavior. |
| React dashboard integration | Current baseline asset located; live integration unverified | `dashboard/public/data/baseline.json` is present. The assessment evidence does not establish a live MQTT stream or experimental-model UI path. |
| Dataset improvement | Blocked on evidence and data collection | Resolve the legitimate CSV/PCAP pairing and acquire independently identified flood sessions before claiming leakage-safe evaluation. |

### Phase 3B investigation conclusions to preserve

- Phase 3A is approved, but its derived-feature proposals are not all
  formulas or fully specified extraction contracts.
- The original MQTTset PCAPs have been recovered, but their existence alone
  does not establish capture/session independence.
- The six source CSVs have candidate frame, stream, endpoint, time and MQTT
  client fields but no verified explicit capture/session ID.
- The observed flood source has one TCP stream. Row duplication in an
  augmented dataset does not create independent flood groups.
- `legitimate_1w.csv` contains 11,915,716 rows while the previously recorded
  streaming frame count for `capture_1w.pcap` was 9,889,928, a difference of
  2,025,788. The cause remains unknown; the large PCAP must not be rescanned
  merely to repeat the prior check.
- The recovered package documents TShark use generally, but no historical
  TShark command/version/export configuration or reproducible PCAP-to-CSV
  procedure was found.

## B. Components reusable without modification

Reuse is conditional on preserving their present baseline-facing behavior.

1. **Saved baseline model and preprocessing artifacts** can remain a frozen
   comparison point. Do not retrain, overwrite, or repoint the baseline API
   at experimental artifacts.
2. **The baseline's ordered feature list** is useful as a compatibility
   reference. `src/feature_extractor.py` and
   `src/feature_validator.py` contain the same 33-name order, but the
   experimental contract should load and validate one versioned schema
   rather than maintain another independent list.
3. **TShark as an offline dissector** can be used for repeatable PCAP
   experiments after pinning its version, configuration, decode-as rules,
   filters, and output settings. Current defaults are not evidence of
   historical-export equivalence.
4. **Existing unit-test infrastructure and test modules** can be extended
   or used as regression references after their actual assertions are
   reviewed. No real capture should be made a mandatory large-file unit
   test.
5. **Current FastAPI baseline endpoint and dashboard** can continue serving
   the original model and its current UI. New experimental routes, model
   artifacts, schemas, and UI state should be explicitly namespaced.
6. **Phase 3A/3B reports** can be reused as documented design/evidence
   inputs. Each statement should retain its provenance and uncertainty.

No component should be considered suitable for live deployment solely
because it is present or because unit tests exist.

## C. Components requiring improvement or further specification

- **Extractor contract:** specify one prediction record's unit (frame, MQTT
  PDU/message, or window), output cardinality, time basis, packet
  selection, missingness states, decoding errors, and deterministic ordering.
- **TShark invocation:** record binary/version, preferences, plugins,
  environment, decode-as settings, reassembly settings, filter, field
  occurrence policy, locale, and exact command arguments. Surface stderr,
  non-zero exit status, timeouts, truncated input and partial output.
- **Feature schema:** define raw type, units, normalization, domain, packet
  applicability, and version for each feature. Make the order and types
  machine-readable and reject incompatible schema versions.
- **Validation:** distinguish unavailable category metadata from successful
  compatibility; do not treat a failed category load as an affirmative
  compatibility result. Preserve actionable error details.
- **Stream handling:** establish correct TCP reassembly, MQTT framing,
  multiple MQTT PDUs per segment, retransmission behavior, and direction/
  session state.
- **Preprocessing/model:** implement and evaluate a separate future pipeline
  with numeric, Boolean, categorical, missingness and unknown-category
  policies. Do not reinterpret the existing FrozenCategoryEncoder contract.
- **API/runtime:** add versioned experimental request/response contracts,
  resource limits, model identity, health/readiness and structured errors
  without altering the existing `/predict` semantics.
- **Live monitoring/UI:** define broker capture/authorization, transport,
  buffering, backpressure, privacy/retention, alert payload, and reconnect
  behavior before wiring a dashboard.
- **Dataset:** establish capture/session/attack-run identifiers and collect
  independent flood sessions. Resolve the legitimate CSV/PCAP discrepancy
  from provenance evidence, not inference.

## D. Exact extraction requirements for the 33 original features

The names and order below are the list in
`src/feature_extractor.py::DEFAULT_FEATURES` and
`src/feature_validator.py::EXPECTED_FEATURES`. They are the compatibility
surface of the baseline, not a recommendation to retain exact categorical
representation in a future model.

For each field, the experimental extractor must:

1. Request the exact named TShark field (or document a verified equivalent),
   preserving its unmodified raw value alongside any transformed value.
2. Record whether it was present, validly zero, not applicable, applicable
   but missing, or undecodable. Do not collapse these states to zero or an
   empty string.
3. Preserve the source frame/PDU and TCP stream linkage, timestamps, field
   occurrence index, and extractor/schema version in provenance metadata.
4. Define the raw type, units, legal range, packet applicability and
   transformation in the versioned feature contract before model training.
   `TBD` below means the precise rule remains an implementation prerequisite,
   not an inferred fact.

| # | Original feature | Extraction requirement / type candidate | Applicability and unresolved requirement |
|---:|---|---|---|
| 1 | `tcp.flags` | Extract the TCP flags field; preserve raw representation and expose a separately specified bit/Boolean representation only in the experimental schema. | TCP packet field. Define bit mapping, encoding, and behavior for non-TCP records. |
| 2 | `tcp.time_delta` | Extract the exact TShark value and timestamp context; preserve raw numeric precision and units. Do not round arbitrarily. | TCP timing field. Define stream/packet basis, first-packet behavior, retransmission handling, and any window features. |
| 3 | `tcp.len` | Extract TCP segment payload length as an integer-valued field, retaining the raw export. | TCP packet field. Confirm TShark field semantics and zero-length/control packet handling. |
| 4 | `mqtt.conack.flags` | Extract the raw CONNACK flags value. | CONNACK-specific. Specify not-applicable versus missing/decode failure. |
| 5 | `mqtt.conack.flags.reserved` | Extract the reserved CONNACK flag bit as raw plus a specified Boolean/integer form. | CONNACK-specific. Confirm TShark field presence and valid domain. |
| 6 | `mqtt.conack.flags.sp` | Extract the CONNACK session-present flag as raw plus specified Boolean form. | CONNACK-specific. Define presence and domain validation. |
| 7 | `mqtt.conack.val` | Extract the CONNACK return/reason value without string/integer coercion ambiguity. | CONNACK-specific. Pin MQTT version and TShark naming/semantics. |
| 8 | `mqtt.conflag.cleansess` | Extract CONNECT clean-session/clean-start flag as raw plus specified Boolean form. | CONNECT-specific. Define MQTT-version-specific meaning. |
| 9 | `mqtt.conflag.passwd` | Extract the CONNECT password-flag field, not the password payload. | CONNECT-specific. Define absent versus false; never log credential content. |
| 10 | `mqtt.conflag.qos` | Extract the CONNECT will-QoS bits/value as raw plus specified numeric/category form. | CONNECT-specific. Define meaning when will flag is false. |
| 11 | `mqtt.conflag.reserved` | Extract reserved CONNECT flag bits as raw. | CONNECT-specific. Define bit representation and invalid/reserved values. |
| 12 | `mqtt.conflag.retain` | Extract CONNECT will-retain flag as raw plus specified Boolean form. | CONNECT-specific. Define meaning when will flag is false. |
| 13 | `mqtt.conflag.uname` | Extract the CONNECT username-flag field, not the username content. | CONNECT-specific. Define absent versus false; avoid exposing identity content. |
| 14 | `mqtt.conflag.willflag` | Extract the CONNECT will flag as raw plus specified Boolean form. | CONNECT-specific. Drives applicability of Will-related fields; state rules must be explicit. |
| 15 | `mqtt.conflags` | Extract the complete CONNECT flags field, preserving raw form and bit-level source. | CONNECT-specific. Define relationship to individual `mqtt.conflag.*` values and avoid inconsistent duplicate representations. |
| 16 | `mqtt.dupflag` | Extract the MQTT DUP flag as raw plus specified Boolean form. | MQTT-header field. Define applicable message types and absent behavior. |
| 17 | `mqtt.hdrflags` | Extract the MQTT fixed-header flags field as raw; specify bit interpretation separately. | MQTT-header field. Define per-control-packet legal/invalid combinations. |
| 18 | `mqtt.kalive` | Extract the CONNECT keep-alive value as numeric with documented units. | CONNECT-specific. Confirm seconds/field semantics and protocol-version behavior. |
| 19 | `mqtt.len` | Extract MQTT Remaining Length as integer-valued raw field. | MQTT control packet. Specify malformed/partial packet behavior. |
| 20 | `mqtt.msg` | Preserve original payload value only in the compatibility/raw layer; derive separately versioned payload summaries for experiments. | PUBLISH/payload-dependent. Define byte source, encoding, reassembly, privacy and size limits. |
| 21 | `mqtt.msgid` | Extract packet identifier as integer-valued raw field. | Applicable only to relevant control packet types; enumerate exact types and valid range. |
| 22 | `mqtt.msgtype` | Extract MQTT control-packet type as a stable integer/category with protocol-version context. | MQTT packet. Define canonical values and handling for malformed/unknown types. |
| 23 | `mqtt.proto_len` | Extract protocol-name length as integer-valued raw field. | CONNECT-specific. Confirm TShark semantics and absent state. |
| 24 | `mqtt.protoname` | Extract protocol name as categorical/text raw value. | CONNECT-specific. Define exact string normalization and unknown values. |
| 25 | `mqtt.qos` | Extract QoS value as integer/category, preserving raw source. | Packet-type dependent. Enumerate applicable types and valid values. |
| 26 | `mqtt.retain` | Extract RETAIN flag as raw plus specified Boolean form. | Packet-type dependent. Define applicable types and absent state. |
| 27 | `mqtt.sub.qos` | Extract subscription QoS entries with occurrence order retained. | SUBSCRIBE and potentially multiple filters. Define whether one row per filter or a list/window aggregation. |
| 28 | `mqtt.suback.qos` | Extract SUBACK granted-QoS entries with occurrence order retained. | SUBACK and potentially multiple entries. Define row/cardinality policy. |
| 29 | `mqtt.ver` | Extract protocol version as integer/category with TShark version and decode context. | CONNECT-specific. Define unknown/legacy values and decoder compatibility. |
| 30 | `mqtt.willmsg` | Preserve decoded Will payload only in the compatibility/raw layer; apply separate payload-summary and privacy rules experimentally. | CONNECT-specific and conditional on Will flag. Define encoding, size and missingness. |
| 31 | `mqtt.willmsg_len` | Extract Will payload length as integer-valued field. | CONNECT-specific and conditional on Will flag. Define units and zero/absent distinction. |
| 32 | `mqtt.willtopic` | Preserve decoded Will topic as raw categorical/text value. | CONNECT-specific and conditional on Will flag. Define normalization and privacy. |
| 33 | `mqtt.willtopic_len` | Extract Will topic length as integer-valued field. | CONNECT-specific and conditional on Will flag. Define units and zero/absent distinction. |

The table gives exact field selectors and highlights type/applicability
questions; it does not assert that every MQTT packet contains every field.
Before extraction code is implemented, validate the table against the
Phase 3A machine-readable design, pinned TShark field definitions, and
protocol fixtures. Retain the original 33-feature compatibility path as a
separate version; derived features must not silently replace its inputs.

## E. Missingness and packet applicability

The experimental record contract must distinguish at least:

- **Present:** the field was decoded and has a value.
- **Valid zero/false:** the field is applicable, decoded, and its valid
  value is zero or false.
- **Not applicable:** the decoded packet type/protocol state does not define
  the field.
- **Applicable but missing:** the packet should contain the field, but it
  was absent from the decoded record.
- **Undecodable/unknown:** the bytes or protocol context did not permit a
  trustworthy value.

Each field must carry a value plus a state (or an equivalent typed
representation); a scalar `0`, empty string, or null alone is insufficient
to encode all these cases. Record decoder warnings separately from
not-applicable states. Never impute not-applicable fields as though they
were measured zero. Any future imputation and presence-indicator policy
must be fitted using training data only and serialized with the experimental
model.

Packet applicability must be generated from the decoded MQTT control
packet and field definitions, not inferred from a missing output cell.
The exact field-to-control-packet matrix—including CONNECT, CONNACK,
PUBLISH, SUBSCRIBE, SUBACK, PINGREQ, PINGRESP and DISCONNECT—remains a
contract task. Will fields are conditional on CONNECT flags. Multiple
subscription/grant entries require an explicit cardinality strategy.

## F. TCP streams, MQTT framing, and multiple messages

The extraction unit must be explicitly chosen. For live classification, an
MQTT PDU/message is the natural candidate, but it must be confirmed against
the intended model target and labeled training evidence. A PCAP frame is
not necessarily one MQTT message:

- A TCP segment can contain only part of an MQTT fixed header or body.
- An MQTT message can span multiple TCP segments.
- One TCP segment can contain multiple MQTT messages.
- TCP retransmissions, out-of-order delivery, stream direction and connection
  lifecycle can affect reconstructed bytes.

The experimental design therefore needs TCP stream reassembly and MQTT
framing, with a stable message identifier linking the PDU to contributing
frames, stream, direction and timestamps. Define whether packet-level
features are attached to the first, last, or all contributing frames and
how repeated/multiple PDUs are emitted. Do not duplicate one PDU into
multiple training examples without an explicit labeling policy.

TShark may provide dissector reassembly, but the current default `mqtt`
display filter does not by itself prove correct record cardinality or
historical CSV parity. Verify behavior using controlled fixtures for
fragmented messages, coalesced PDUs, retransmission, out-of-order data,
malformed lengths, reconnects and both traffic directions. Establish
resource bounds and flush behavior for incomplete streams.

## G. Deterministic extraction and reproducibility

Every extraction artifact should record:

- Input capture path or stable capture ID, file hash, size and format.
- Extractor package/version and feature-contract version.
- TShark executable path, exact version/build, command arguments,
  preferences, plugins, decode-as mappings, reassembly settings and locale.
- Display/capture filters and selected fields, occurrence/aggregation and
  output format settings.
- Start/end time, exit code, stderr, warnings, record count, and whether
  partial results were produced.
- Stable ordering and identifiers for capture, frame, stream, direction and
  decoded MQTT message.
- A manifest tying source data, labels and group IDs to each emitted row.

Repeated extraction of the same input under the same pinned environment
must yield byte-equivalent canonical records and manifest, or a documented
stable semantic equivalence. Test that invariant on small fixtures.
Timestamp-sensitive calculations must define precision, clock source and
timezone; feature transformations must avoid nondeterministic global state.
Do not silently skip malformed records or TShark errors.

The historical exporter settings are not present in the recovered dataset
package. Thus reproducibility of the original CSV exports cannot currently
be asserted.

## H. Testing requirements and expected outputs

Existing test files:

- `tests/test_feature_extractor.py`
- `tests/test_feature_validator.py`

They should be assessed and extended; this plan does not assert their
current coverage or passing status. Do not use the 1 GB legitimate PCAP as a
routine test fixture. Tests should use small synthetic PCAP/PCAPNG files
with known byte/frame/PDU expectations and fixtures that do not contain
credentials or sensitive payloads.

Required test groups and expected outputs:

| Test group | Expected output / assertion |
|---|---|
| Schema loading | Exactly 33 baseline names in exact order; reject duplicate, missing, extra or malformed schema; experimental schema has a distinct version. |
| TShark discovery and invocation | Version/build captured; missing binary, timeout, non-zero exit and stderr surfaced as explicit errors; no success-shaped partial result. |
| Field extraction | Fixture output has deterministic columns/types and values matching known TShark decode; raw values preserved. |
| Packet applicability | Each tested packet has correct present/not-applicable/applicable-missing/undecodable state; a valid zero remains distinguishable from absence. |
| MQTT framing | One MQTT message split over segments reconstructs once; multiple messages in one segment emit the specified count; malformed/incomplete messages are reported. |
| TCP behavior | Stream direction, retransmission and ordering rules are deterministic; packets from distinct streams do not share state. |
| Payload summaries | Known byte fixtures produce exact length, printable ratio, diversity and entropy outputs; text/binary handling and size limits are stable. |
| Reproducibility | Repeated extraction produces canonical identical output and manifest with pinned dependencies. |
| Validator | Missing/unseen/invalid categories are reported separately; category-load failure makes compatibility unknown/false, not silently compatible. |
| API contract | Versioned experimental API accepts only its declared schema, returns prediction/diagnostics with model and extractor versions, and leaves baseline `/predict` behavior unchanged. |
| Live path | Bounded buffering, reconnect and backpressure tests; deterministic distinction between capture loss and traffic anomalies. |
| Dashboard | API version/model identity shown; loading, stale, disconnected and error states do not look like normal/benign results. |
| Dataset groups | Every record has source/capture/session/attack-run provenance or an explicit unknown marker; split audit reports groups and class support without training. |

Expected output artifacts should include a versioned feature table, extraction
manifest, per-record provenance, validation report, test fixtures and
machine-readable test results. Do not generate any of these in the current
read-only assessment.

## I. Separation from the baseline

The experimental implementation should use a separate package namespace,
artifact root, configuration and API path. Do not overwrite
`models/rf_baseline_seed7/20261015_151127`, its `features.json`,
preprocessing artifacts, or baseline metrics. Do not change the existing
baseline `/predict` request/response behavior.

Recommended separation:

- New extractor/contract code under an explicitly versioned experimental
  module or `experiments/phase_3b_implementation/` subpackage.
- New feature schema and preprocessing artifact version, with immutable
  baseline schema referenced only for comparison.
- Experimental model artifacts in a new directory carrying schema,
  training-data manifest, code/dependency versions and evaluation split
  IDs.
- Experimental FastAPI route with explicit request version and model ID;
  no automatic fallback between experimental and baseline models.
- Separate dashboard labels/route/state identifying experimental results.
- Tests asserting baseline artifacts are unchanged and baseline routes
  retain their previous contract.

The final directory/module layout is a project decision to make before code
changes; the paths above are isolation requirements, not a claim that such
components already exist.

## J. Dataset improvement track

1. **Legitimate source alignment:** obtain authoritative upstream release
   metadata, checksums, conversion logs or row/frame mappings to explain the
   11,915,716 CSV rows versus the prior 9,889,928 PCAP frame count. Do not
   rescan the large PCAP or guess a cause.
2. **Independent flood sessions:** collect multiple separately initiated
   and captured MQTT flood sessions. Store capture ID, attack-run/session
   ID, client ID where safe, TCP stream mapping, configuration, timestamps,
   attack tool/version and label provenance. A new random split or repeated
   rows from one stream is not independent data.
3. **Capture provenance:** define a manifest for every class/capture and
   document devices, broker, network topology, capture interface,
   time synchronization, TShark settings and collection boundaries.
4. **Group support audit:** count independent capture/session groups per
   class and ensure each intended evaluation fold can contain the required
   classes. If flood remains one group, do not claim a leakage-safe
   six-class test split.
5. **Group-aware evaluation:** split by capture or attack session, not
   randomly by row. Compare capture-held-out and, where possible,
   time-blocked results; report per-class precision/recall/F1, macro F1,
   balanced accuracy and confusion matrix with group counts and uncertainty.
6. **Leakage review:** keep capture/session identifiers out of model
   features; check for time, endpoint, client, exporter, and augmentation
   artifacts that reveal labels or groups.
7. **Data use governance:** define payload privacy/redaction, retention,
   collection authorization and whether new synthetic attack traffic is
   permitted before live capture.

## K. Recommended implementation order and dependencies

| Order | Task | Depends on | Exit condition |
|---:|---|---|---|
| 1 | Freeze baseline protection and create a versioned experimental feature/extraction contract | Existing Phase 3A design and baseline artifact inventory | Contract defines output unit, field names/order, types, units, packet applicability, missing states, errors and schema version; baseline checksums/behavior recorded. |
| 2 | Resolve user decisions and specify TCP/PDU and payload boundaries | Task 1; choices in section L | Approved reassembly, record-cardinality, payload privacy and unknown-category policies. |
| 3 | Build small deterministic PCAP fixtures and extraction conformance tests | Tasks 1-2 | Golden tests cover packet types, missingness, stream fragmentation/coalescing and errors. |
| 4 | Implement isolated experimental PCAP/TCP/MQTT extraction | Tasks 1-3 | Extractor emits versioned records plus provenance and passes fixtures; no baseline module/artifact changes. |
| 5 | Implement live MQTT ingestion using the same PDU/feature contract | Task 4; broker capture authorization and runtime choices | Live and PCAP paths produce semantically equivalent records for the same traffic fixtures, with bounded buffering and errors. |
| 6 | Create training/evaluation dataset manifest and collect independent groups | Dataset track J; external provenance/data collection | Capture/session/attack-run IDs and sufficient independent support by class, especially flood. |
| 7 | Implement future preprocessing and experimental model pipeline | Tasks 1-6; unknown-category and metric/split decisions | Reproducible, group-aware held-out evaluation with required per-class and aggregate metrics. |
| 8 | Add separately versioned FastAPI route and contract tests | Tasks 4, 5 and 7 | Experimental endpoint can be run alongside unchanged baseline endpoint. |
| 9 | Integrate the React dashboard | Task 8 and an agreed UX/alert contract | UI clearly distinguishes baseline/experimental model, data freshness, errors and unknown states. |
| 10 | End-to-end acceptance and operational review | Tasks 1-9 | Regression, reproducibility, privacy, resource and leakage checks pass; limitations documented before deployment. |

## L. Unresolved decisions and explicit unknowns

These are not decided by this assessment:

- Whether the experimental prediction unit is a TCP frame, MQTT PDU,
  connection/session, or rolling window.
- Exact feature transformations, numeric units, and per-packet applicability
  for all fields; especially TCP timing, TCP flags, MQTT flag bitfields,
  repeated SUBSCRIBE/SUBACK values, and Will fields.
- Whether payload content is retained at all, how it is redacted, and which
  payload summaries are authorized and stable under TShark/stream
  reassembly.
- Whether TCP timing features use inter-arrival values, rolling/window
  statistics, or both, and how the first packet/reconnect is handled.
- How unknown categories are represented at inference and whether high
  cardinality `mqtt.msg` is excluded from the future model while preserved
  in the baseline compatibility path.
- How to distinguish a genuinely absent field from a decoder failure in
  each packet type.
- Whether local broker capture, mirrored traffic, or a broker plugin is the
  authorized live-monitoring source; credentials, TLS and payload privacy
  requirements are unknown.
- Exact FastAPI endpoint shape, model-selection policy, dashboard alert
  behavior, retention and operational deployment environment.
- Historical TShark version/export configuration and the cause of the
  legitimate CSV/PCAP discrepancy.
- Availability and feasibility of collecting multiple independently
  identified flood captures and other class-specific capture/session groups.
- Whether available group support can preserve all six classes in every
  intended held-out split. No actual split was performed in this assessment.

## First implementation task

**Create and approve a versioned experimental feature/extraction contract
with golden fixture expectations, while freezing the baseline artifacts and
API contract.** This is the prerequisite for extractor, stream handling,
preprocessing, API, and dashboard work. The contract task must explicitly
settle the output record unit, the 33 source field selectors and types,
packet applicability/missingness states, TCP reassembly and multi-PDU
cardinality, timing definitions, payload privacy, and unknown-category
policy. Do not start modifying the existing extractor or integrating live
traffic until those decisions are recorded and the independent-data
limitations are represented in the evaluation plan.
