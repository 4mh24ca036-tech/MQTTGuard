# MQTTGuard Phase 3B Readiness Assessment

**Assessment scope:** Readiness only. No feature pipeline, model, prediction,
or live-monitoring implementation was started. This report is the only file
created for this assessment.

## Executive summary

**Final verdict: NOT READY.**

Phase 3A supplies a useful high-level feature design, and the original
baseline can remain isolated while a new experimental pipeline is developed.
However, several implementation-critical conditions are not evidenced or
settled: historical MQTTset PCAP/export provenance is unavailable; derived
feature definitions and packet/missingness rules are not yet deterministic;
the available data does not establish independent capture/session groups;
and the unknown-value and raw-payload policies have not been approved.

Some source CSVs do contain `frame.number`, `frame.time_epoch`, `tcp.stream`,
IP addresses and MQTT client IDs. Those fields could support further grouping
investigation, but the model manifest does not identify captures or sessions,
the existing training run did not use group-aware splitting, and the current
feature extractor emits only the 33 model features. Their presence is not
proof that leakage-safe, class-supported evaluation groups are available.

The project could proceed despite unavailable historical PCAPs only if the
resulting extraction-equivalence uncertainty is explicitly accepted. That
acceptance, the outstanding representation choices and separate Phase 3B
implementation authorization have not been established by the Phase 3A
approval or by this readiness-assessment request.

## Six-condition readiness matrix

| Condition | Status | Evidence found | Missing information | Recommended action | User approval required? |
|---|---|---|---|---|---|
| **1. Data and capture evidence** | **REQUIRES USER DECISION** | Phase 2D reports that the original MQTTset PCAPs and historical exporter command/settings were not found. The repository contains `mqttguard_test.pcap`, but it is the independent test capture, not the original training capture. The current test extraction used TShark 4.6.9; that does not establish the historical version or settings. Phase 3A records this uncertainty and permits proceeding only if it is explicitly accepted. | Original paired PCAPs, CSV-to-frame alignment, historical TShark/Wireshark version, filters, decode-as mapping, field/occurrence options, timestamp precision and CSV missing-value policy. No explicit acceptance of proceeding without this evidence was found. | First seek the original PCAPs and extraction configuration. If unavailable, decide explicitly whether to accept the limitation and carry it into the experiment protocol and claims. Do not represent independent-capture comparison as historical extraction equivalence. | **Yes** — choose evidence recovery or explicit acceptance of uncertainty. |
| **2. Feature contract** | **PARTIALLY READY** | `feature_design.json` includes all 33 original features, recommended representations, rationale, missing-value handling, packet applicability, risks, and ten derived-feature proposals. The Markdown decision summary has the corresponding 33-feature decision table and candidate families. | Several derived definitions remain candidate-level: timing transform scale and handling of negative/first-frame values; timing-window size, statistics, warm-up and reset; exact TCP/MQTT flag masks and bit mapping by protocol version/type; payload byte boundaries, printable-byte definition, diversity normalization, entropy convention, zero-byte behavior, and text/binary criteria. MQTT version-specific field applicability, repeated-field aggregation, and Will applicability are not fully defined. | Before coding, approve a versioned feature contract with exact units, formulas, accepted ranges, parser failure behavior, packet-type rules and test vectors. Keep original versus derived feature lineage explicit. | **Yes** — representation trade-offs and exact definitions need approval. |
| **3. Deterministic feature extraction** | **NOT READY** | The existing extractor invokes TShark with a configurable display filter (default `mqtt`), optional decode-as, and exports the 33 features as strings while preserving empty fields. Documentation identifies encrypted MQTT limitations and warns that multiple MQTT messages in one TCP segment may not all be represented by default field extraction. Phase 2D says the training CSVs have no non-null values in any of the four `mqtt.will*` columns. | There is no demonstrated end-to-end implementation or reproducibility test for the proposed transformed features. Timing requires stream identity/order and causal state. Payload work requires byte-boundary, TCP reassembly, segmentation, multiple-message, TLS and malformed-packet rules. Will values have no training examples for validation. The current extractor does not export explicit capture/stream/frame metadata with its 33-column output. | Specify the extractor contract and create deterministic unit/PCAP fixtures for packet types, retransmissions, segmentation, reassembly, missing versus decode failure, empty PUBLISH, and Will-present CONNECT. Establish which traffic is unsupported and how it is reported before model fitting. | **Yes** — approve unsupported-traffic and applicability behavior; implementation remains blocked until definitions and fixtures exist. |
| **4. Leakage-safe data splitting** | **NOT READY** | The raw six CSV headers include `frame.number`, `frame.time_epoch`, `tcp.stream`, `ip.src`, `ip.dst` and `mqtt.clientid`. The saved manifest records source paths, row counts, offsets, file hashes and dtypes, not capture/session IDs. The saved `run_config.json` documents a shuffled 70/30 row split with `stratify: null`, no deduplication or group separation, and global category vocabularies built before splitting. | It is unknown whether each CSV represents one capture or several, whether stream IDs are capture-local, whether rows can be mapped to independent capture/session/device/campaign groups, and how many such independent groups exist per class. The current extractor output omits grouping metadata. The very small `flood` source has only 613 rows, but independent capture support is not reported. | Inventory capture/session identity and class support before selecting a split. Prefer capture/session/device/campaign group holdouts and fit all preprocessing on training groups only. If identities cannot be recovered, propose a time-blocked/source-file-plus-stream split only as a limited fallback; document that it does not establish independent-capture generalization and check class support before using it. | **Yes** — approve any fallback and its stated limitations; data-group availability must first be verified. |
| **5. Preprocessing and evaluation** | **PARTIALLY READY** | Phase 3A recommends numeric/Boolean/categorical handling, training-fold-only fitting, explicit missing/applicability/decode states, an observable unknown-value policy, class-imbalance ablations, and macro F1, balanced accuracy, per-class precision/recall, fixed-order confusion matrix, support and coverage/rejection reporting. The baseline `FrozenCategoryEncoder` fills nulls with zero then performs exact category membership and raises on unseen categories. | The new pipeline's actual imputation/status encoding and unknown-category behavior are not chosen. A sentinel alone does not teach a model how to behave on unseen values. Primary metric, validation protocol/repeats, group-level uncertainty reporting, class support thresholds and acceptance criteria are not specified. Whether raw high-cardinality `mqtt.msg` is excluded from the primary model or kept for an ablation is unresolved. | Choose a conservative, explicit novelty behavior (e.g. reject/abstain with measured coverage unless unknown cases are represented during training) rather than silently mapping to known values. Predeclare metrics, fixed class order, group-level evaluation and ablations. Decide raw `mqtt.msg` scope before defining the new schema. | **Yes** — approve unknown-value, missingness, payload and evaluation policies. |
| **6. Authorization and baseline protection** | **REQUIRES USER DECISION** | The Phase 3A artifacts state that the baseline must remain unchanged and any Phase 3B work must be separately versioned. The project already separates experiment artifacts from baseline artifacts, so isolation is feasible in principle. This request explicitly limits work to assessment and prohibits implementation. | No explicit authorization to begin Phase 3B implementation was found. The destination/versioning convention, baseline comparison protocol and whether raw payload is permitted in an experimental model are not approved. | Keep the current baseline read-only. Once blocking evidence and design decisions are resolved, obtain explicit Phase 3B authorization and define a separate artifact location/name before implementation. | **Yes** — separate implementation authorization is required. |

## Evidence reviewed

### Phase 3A design

- `experiments/phase_3a_feature_design/feature_design.json`
- `experiments/phase_3a_feature_design/PHASE_3A_DECISION_SUMMARY.md`

The JSON contains 33 original feature definitions in the saved schema order,
ten derived-feature candidates, six missingness states, packet applicability
for CONNECT, CONNACK, PUBLISH, SUBSCRIBE, SUBACK, PINGREQ, PINGRESP,
DISCONNECT and TCP without decoded MQTT, plus six Phase 3B entry conditions.
These are design proposals, not implemented or validated extraction rules.

### Representation and incompatibility investigations

- `experiments/phase_2c_representation_probe/PHASE_2C_REPRESENTATION_PROBE_REPORT.md`
- `experiments/phase_2d_incompatibility_investigation/PHASE_2D_INVESTIGATION_REPORT.md`

Phase 2C found **0/21** fully compatible Test A records and **0/70** Test B
records after the supported hexadecimal, numeric and Boolean conversions.
Timing, blank fields and new payload categories remained incompatible. Phase
2D reports 23,393 distinct training `tcp.time_delta` values; the source
payload column has 49,961 distinct non-null values; the four Will columns
have no non-null values across the six source CSVs; and source blanks were
parsed as nulls then filled with zero by baseline training. The test
extractor instead preserves empty strings. The reports explicitly state that
the original MQTTset PCAPs and historical export settings were not located.

### Saved baseline inputs and behavior

- `models/rf_baseline_seed7/20261015_151127/features.json`
- `models/rf_baseline_seed7/20261015_151127/dataset_manifest.json`
- `models/rf_baseline_seed7/20261015_151127/preprocessing.py`
- `models/rf_baseline_seed7/20261015_151127/train_rf.py`
- `models/rf_baseline_seed7/20261015_151127/run_config.json`

The saved schema contains 33 ordered features. Baseline preprocessing
selects named columns, fills parsed nulls with numeric zero, constructs
global categorical vocabularies and encodes exact category membership; the
inference encoder raises on unseen values. The saved training run reports a
shuffled, unstratified 70/30 row split, vocabulary construction before the
split, no deduplication and no group-separated split. Its configuration
explicitly calls out these limitations. This assessment does not treat the
baseline metrics as evidence that the proposed future representation works.

The six training CSV headers include frame number, frame timestamp, TCP
stream, IP endpoints and MQTT client ID. They do not establish an explicit
capture/session identifier or an independently validated grouping scheme.
The model manifest does not store capture/session mappings. The current
extractor and its documentation describe 33-feature TShark extraction, not
the extra grouping metadata needed by a future evaluation pipeline.

### Relevant current extractor documentation and repository evidence

- `src/README.md`
- `FEATURE_EXTRACTION_README.md`
- `src/feature_extractor.py`
- `src/feature_validator.py`
- Project-root PCAP inventory: `mqttguard_test.pcap` was present; no original
  MQTTset PCAP or PCAPNG was found in the repository inventory.

The existing extractor defaults to the `mqtt` display filter, supports an
optional decode-as mapping, exports the fixed 33 fields and preserves empty
strings. Its documentation notes encrypted traffic and multiple MQTT
messages per TCP segment as limitations. This is evidence about the current
extractor, not proof of the historical MQTTset extraction configuration.

## Unresolved technical decisions

The recommendations below are not approved decisions and should not be
implemented until the relevant choices are confirmed.

1. **Original PCAPs and extraction settings**
   - **Choices:** obtain the original PCAPs/settings and compare aligned
     frames; or proceed with current evidence while explicitly accepting
     irreducible historical extraction uncertainty.
   - **Trade-off:** obtaining the evidence can resolve representation and
     missingness ambiguities but may be infeasible. Accepting uncertainty
     permits a new experiment sooner but cannot establish equivalence to the
     original export.
   - **Recommendation:** seek paired PCAPs, frame mapping and exporter
     configuration first. If unavailable, require explicit acceptance and
     state that the experiment evaluates a new representation, not a
     faithful reproduction of the historical extraction.

2. **Exact definitions and units for derived features**
   - **Choices:** implement only simple scalar features first, or implement
     the full proposed families after defining each formula.
   - **Trade-off:** a smaller, predeclared feature set is easier to test and
     attribute; broader families may capture more context but increase
     ambiguity and leakage/state risks.
   - **Recommendation:** approve a minimal deterministic contract first.
     Specify byte units and boundaries; printable-byte set; diversity as
     count or normalized proportion; entropy base and empty/single-byte
     behavior; timing transform and training-only scale; and every flag
     bit's source mask, protocol version and packet type.

3. **Missing, not-applicable, undecoded and valid-zero values**
   - **Choices:** encode separate state categories/indicators; reject records
     with unresolved states; or use a defined imputation plus explicit
     indicators.
   - **Trade-off:** distinct states preserve semantics but expand the
     contract and require reliable packet/decode evidence. Collapsing states
     simplifies inputs but can turn absence into a misleading zero or false.
   - **Recommendation:** preserve the distinctions in the data contract and
     retain an explicit `unknown` state when the source cannot distinguish
     causes. Decide how each state is encoded and what to do when packet
     applicability itself is unknown; do not inherit baseline `fillna(0)`
     as semantic truth.

4. **TCP timing and stream context**
   - **Choices:** raw unrounded stream delta; a train-fitted monotonic
     transform; causal per-stream window summaries; or a predeclared
     combination.
   - **Trade-off:** raw values preserve units and information but have
     capture-dependent distributions. A transform may reduce skew but its
     scale must be learned only from training groups. Window statistics add
     burst context but require stream state, warm-up/reset rules, ordering
     and strict prevention of future-packet or split-boundary leakage.
   - **Recommendation:** compare raw timing first with one predeclared
     training-fitted transform. Add window summaries only after defining
     packet-count/time window, summary functions, initial-state behavior,
     stream reset and out-of-order/retransmission treatment. Do not round or
     quantize to the baseline vocabulary.

5. **MQTT payload representation, reassembly and `mqtt.msg` scope**
   - **Choices:** retain raw payload as an exact or byte-derived input; use
     only summary features; exclude raw payload from the primary model and
     test it separately; or omit payload data entirely.
   - **Trade-off:** raw payload has content information but its 49,961 source
     categories are high-cardinality, exact matching will not generalize to
     new messages, and payloads may contain sensitive data. Summaries
     generalize better but lose content/order. Any choice depends on correct
     message boundaries, TCP reassembly, multiple messages per segment,
     empty payload handling and TLS visibility.
   - **Recommendation:** do not make exact raw payload categories the
     primary feature in the future pipeline. Prefer byte-derived summaries
     in a controlled ablation, subject to privacy review and verified
     extraction; decide explicitly whether raw `mqtt.msg` is excluded from
     the primary schema or retained only for a constrained comparison.

6. **Capture/session-aware train/test splitting**
   - **Choices:** split by verified capture/session/device/campaign groups;
     use a time-blocked split within a source when no group identity is
     available; or defer evaluation until better metadata is obtained.
   - **Trade-off:** group holdout best tests independent generalization but
     requires group IDs and adequate class coverage. A time-blocked or
     source-file-plus-stream split is easier with the current CSV fields but
     may still share devices, sessions or capture conditions and should not
     be described as independent-capture validation.
   - **Recommendation:** inventory and validate group identities first.
     Do not assume one source CSV equals one capture. If only a weaker
     fallback is possible, document its limitation and check per-class
     group support before accepting its results.

7. **Unknown-category and unsupported-input policy**
   - **Choices:** strict record rejection/abstention; a reserved unknown
     category trained with representative unknown examples; or controlled
     vocabulary expansion followed by retraining.
   - **Trade-off:** rejection is observable and avoids pretending an
     unfamiliar value is known, but reduces coverage. A reserved category
     without training examples has no learned semantics. Expanding
     vocabularies requires new training data and a new model version.
   - **Recommendation:** prohibit silent mapping to an arbitrary known
     category. For an initial experiment, use explicit reject/abstain and
     report coverage unless an unknown bucket is supported by training
     examples and its behavior is evaluated. This choice requires approval.

8. **Evaluation protocol and imbalance handling**
   - **Choices:** one fixed group holdout or repeated group-aware folds;
     compare class weighting and other imbalance methods in training folds;
     choose a primary score and any minimum support/coverage criteria.
   - **Trade-off:** repeated group folds provide more evidence but need enough
     independent groups and computation. Small minority-class support makes
     per-class estimates unstable. Accuracy alone is inadequate for the
     imbalanced source.
   - **Recommendation:** predeclare macro F1 as a primary summary alongside
     balanced accuracy, per-class precision/recall, fixed-order confusion
     matrix, support and rejection/coverage. Keep all preprocessing fitted
     within training groups and report group-level uncertainty when the
     number of groups permits. Define class-support and acceptance criteria
     before results are seen.

9. **Will fields**
   - **Choices:** exclude these fields pending evidence; include only
     applicability/status indicators; or include actual Will values and
     summaries after obtaining representative data.
   - **Trade-off:** no non-null training examples support learning a
     distribution for the four fields. Including fill-derived zeros as
     ordinary values would not establish behavior for real Will messages or
     topics.
   - **Recommendation:** do not treat the baseline fill-derived categories
     as evidence of Will-field support. Obtain decoded Will examples and
     define behavior before including them as model values.

## Recommended next steps in priority order

1. Decide whether to seek original MQTTset PCAPs/export settings or
   explicitly accept the remaining historical-equivalence uncertainty.
2. Inventory source capture/session/device/campaign identity and per-class
   group support; determine whether the existing frame, timestamp, stream and
   endpoint fields can be mapped to validated groups.
3. Resolve the contract choices above for missingness, TCP timing, flag
   masks, payload boundaries/reassembly, Will fields and unknown values.
4. Define deterministic extraction fixtures and acceptance tests, including
   unsupported/encrypted traffic and records that must be rejected or marked
   undecodable.
5. Predeclare group-aware splits, leakage controls, model comparison,
   class-imbalance ablations, metrics, support/coverage criteria and
   uncertainty reporting.
6. Decide whether raw `mqtt.msg` is excluded from the primary experimental
   schema or retained only in a controlled ablation; obtain any required
   privacy approval.
7. After these blockers are resolved, obtain explicit Phase 3B
   implementation authorization and use a separate versioned experiment
   location. Keep the saved baseline artifacts and production pipeline
   unchanged.

## Final verdict

# NOT READY

The Phase 3A design is a sound starting point, but it does not itself verify
deterministic extraction, establish independent evaluation groups, settle
unknown-value/payload/missingness policies, or authorize implementation.
Proceeding requires the evidence and user decisions identified above. This
assessment makes recommendations but does not resolve those trade-offs or
start Phase 3B.
