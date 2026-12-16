# Phase 2C Detailed Feature Compatibility Diagnostic

## Executive summary

This diagnostic scanned the complete six-file MQTTset training source (not a
row sample): **12,081,179 rows** and all 33 saved model features. It compared
the raw Test A and Test B extraction CSVs with the saved `preprocessing.joblib`
category vocabulary and the saved pipeline encoder. The 33 vocabularies in
those two artifacts are identical.

The results separate two different questions:

- **Raw extracted CSV membership:** TShark output is read as strings and
  retains missing fields as `""`. In this strict representation, **0/21 Test A
  records and 0/70 Test B records** are fully compatible. Across all feature
  cells, the only exact non-empty category match is `mqtt.protoname="MQTT"`
  (4 occurrences in each test); all other raw values, including blanks, fail
  exact membership.
- **Representation-aware diagnostic:** A separate, non-mutating pandas read
  of the same CSVs (default type inference and the training fill value `0`)
  resolves many decimal numeric strings, several Boolean strings, and missing
  fields. It is only a diagnostic; it is not a new preprocessing pipeline or
  a prediction. It still leaves `tcp.flags`, `mqtt.conack.flags`,
  `mqtt.conflags`, `mqtt.hdrflags`, `mqtt.msg`, and some `tcp.time_delta`
  values unseen. Test A has 17 unseen distinct timing values out of 21; Test B
  has 56 out of 64.

The most plausible representation-only discrepancies are zero-padded
hexadecimal flags, ordinary numeric strings, and Boolean text. For the
observed hexadecimal flag values, integer parsing confirms exact value
equivalence to saved padded-hex categories. By contrast, the two non-empty
PCAP `mqtt.msg` values are absent from the model vocabulary, and typed
`tcp.time_delta` values remain unseen. No conversion, substitution, model
change, extractor change, or retraining was performed.

Test B added 49 TCP-port records without an MQTT message type to the 21
MQTT-dissected records. This is consistent with the training sources having
TCP rows without MQTT fields, but does **not** establish that Test B reproduces
the MQTTset packet selection or export process. The original source PCAPs and
their exact exporter/TShark settings are not available.

## Located data and artifacts

All paths below were located in this project and used for the comparison.

| Purpose | Exact path |
|---|---|
| Legitimate training source (`legitimate`) | `C:\MQTTGuard\data\Data\CSV\legitimate_1w.csv` |
| Slowite training source (`slowite`) | `C:\MQTTGuard\data\Data\CSV\slowite.csv` |
| DoS training source (`dos`) | `C:\MQTTGuard\data\Data\CSV\malaria.csv` |
| Malformed training source (`malformed`) | `C:\MQTTGuard\data\Data\CSV\malformed.csv` |
| Flood training source (`flood`) | `C:\MQTTGuard\data\Data\CSV\flood.csv` |
| Bruteforce training source (`bruteforce`) | `C:\MQTTGuard\data\Data\CSV\bruteforce.csv` |
| Saved feature order | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\features.json` |
| Training dtype/row/hash manifest | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\dataset_manifest.json` |
| Saved category vocabulary dictionary | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\preprocessing.joblib` |
| Serialized inference pipeline | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\frozen_pipeline.joblib` |
| Encoder/training implementation | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\preprocessing.py` |
| Training script | `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\train_rf.py` |
| Test A extracted CSV (`-Y mqtt`) | `C:\MQTTGuard\results\filter_compatibility_20261108\test_a_mqtt_only.csv` |
| Test B extracted CSV (`-Y tcp.port==1884`) | `C:\MQTTGuard\results\filter_compatibility_20261108\test_b_tcp_port.csv` |
| Test A validation | `C:\MQTTGuard\results\filter_compatibility_20261108\test_a_validation.json` |
| Test B validation | `C:\MQTTGuard\results\filter_compatibility_20261108\test_b_validation.json` |
| Test A/B experiment summary | `C:\MQTTGuard\results\filter_compatibility_20261108\comparison_summary.json` |
| Existing compatibility report | `C:\MQTTGuard\MODEL_FEATURE_COMPATIBILITY_REPORT.md` |
| Existing representation comparison | `C:\MQTTGuard\FEATURE_REPRESENTATION_COMPARISON.md` |
| Existing root-cause report | `C:\MQTTGuard\FEATURE_COMPATIBILITY_ROOT_CAUSE_REPORT.md` |
| Current extractor (read-only inspection) | `C:\MQTTGuard\src\feature_extractor.py` |

### Source row counts and labels

| Source CSV | Label | Rows scanned |
|---|---|---:|
| `legitimate_1w.csv` | `legitimate` | 11,915,716 |
| `slowite.csv` | `slowite` | 9,202 |
| `malaria.csv` | `dos` | 130,223 |
| `malformed.csv` | `malformed` | 10,924 |
| `flood.csv` | `flood` | 613 |
| `bruteforce.csv` | `bruteforce` | 14,501 |
| **Total** |  | **12,081,179** |

The dataset manifest records each source's dtype **after the training
`fillna(0)` and before category conversion**; it does not preserve a separate
pre-fill dtype field. These are therefore the actual training dtypes entering
categorical conversion, not an assertion about every raw CSV reader's dtype
before fill. For 32 features, that recorded dtype is consistent across the
six files. `mqtt.msg` is `object` in payload-bearing sources and `float64` in
sources where its values are all parsed as missing. Its aggregate training
dtype is therefore `float64` / `object`. Full per-source dtypes and per-source
null, distinct-value, and example counts are included in
`results/phase_2c_detailed_diagnostic/summary.json`.

## Method and interpretation

The training script reads each source CSV with `low_memory=False`, selects the
33 ordered features, and calls `fillna(0)` before categorical encoding. The
saved encoder performs `fillna(0)` on actual pandas nulls, then checks exact
membership in a frozen pandas category vocabulary. It does not parse every
input as text, normalize hexadecimal strings, or provide an unknown-category
fallback.

The extractor's CSV is read in its original form with `dtype=str`,
`keep_default_na=False`; its empty cells remain empty strings. The table below
uses:

- **Original nulls / distinct:** count of pandas null cells and count of
  distinct non-null source values across all six full CSVs, read using the
  source dtype recorded in `dataset_manifest.json`. The null count is taken
  before `fillna(0)`; the dtype label is the recorded training dtype after
  that fill.
- **Vocabulary:** number of categories in the saved `preprocessing.joblib`.
  A category count can exceed the raw non-null unique count because the
  training pipeline fills missing values with zero.
- **A/B empty / distinct:** exact empty-string cell count and the number of
  distinct raw strings, including `""`.
- **Found U/R:** distinct raw strings / raw row occurrences with exact saved
  vocabulary membership.
- **Unseen U/R:** distinct raw strings / raw row occurrences without exact
  membership. Empty strings are counted as unseen in this raw comparison.
- **Typed unseen U:** number of distinct values still unmatched in an
  exploratory `pandas.read_csv` type-inference pass followed by null-fill
  with zero. This last number is not a proposed production transformation.

Every raw TShark feature column is an object/string column. The saved source
dtype shown is the dtype before training converted each feature to categorical.

## Feature-by-feature counts

| Feature | Training dtype (manifest) | Original nulls / distinct | Saved categories | Test A: empty / distinct; found U/R; unseen U/R; typed unseen U | Test B: empty / distinct; found U/R; unseen U/R; typed unseen U |
|---|---|---:|---:|---|---|
| `tcp.flags` | object | 0 / 8 | 8 | 0 / 1; 0/0; 1/21; 1 | 0 / 5; 0/0; 5/70; 5 |
| `tcp.time_delta` | float64 | 0 / 23,393 | 23,393 | 0 / 21; 0/0; 21/21; 17 | 0 / 64; 0/0; 64/70; 56 |
| `tcp.len` | int64 | 0 / 773 | 773 | 0 / 5; 0/0; 5/21; 0 | 0 / 6; 0/0; 6/70; 0 |
| `mqtt.conack.flags` | object | 12,077,887 / 1 | 2 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 1 |
| `mqtt.conack.flags.reserved` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conack.flags.sp` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conack.val` | float64 | 12,077,887 / 2 | 2 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.cleansess` | float64 | 12,077,887 / 1 | 2 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.passwd` | float64 | 12,077,887 / 2 | 2 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.qos` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.reserved` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.retain` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.uname` | float64 | 12,077,887 / 2 | 2 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflag.willflag` | float64 | 12,077,887 / 1 | 1 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.conflags` | object | 12,077,887 / 3 | 4 | 17 / 2; 0/0; 2/21; 1 | 66 / 2; 0/0; 2/70; 1 |
| `mqtt.dupflag` | float64 | 4,716,821 / 2 | 2 | 14 / 2; 0/0; 2/21; 0 | 63 / 2; 0/0; 2/70; 0 |
| `mqtt.hdrflags` | object | 4,469,419 / 13 | 14 | 0 / 6; 0/0; 6/21; 6 | 49 / 7; 0/0; 7/70; 6 |
| `mqtt.kalive` | float64 | 12,077,887 / 6 | 7 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.len` | float64 | 4,469,419 / 93 | 93 | 0 / 5; 0/0; 5/21; 0 | 49 / 6; 0/0; 6/70; 0 |
| `mqtt.msg` | float64, object | 4,716,821 / 49,961 | 49,962 | 14 / 3; 0/0; 3/21; 2 | 63 / 3; 0/0; 3/70; 2 |
| `mqtt.msgid` | float64 | 11,987,612 / 9,998 | 9,999 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.msgtype` | float64 | 4,469,419 / 10 | 11 | 0 / 6; 0/0; 6/21; 0 | 49 / 7; 0/0; 7/70; 0 |
| `mqtt.proto_len` | float64 | 12,077,887 / 1 | 2 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.protoname` | object | 12,077,887 / 1 | 2 | 17 / 2; 1/4; 1/17; 0 | 66 / 2; 1/4; 1/66; 0 |
| `mqtt.qos` | float64 | 4,716,821 / 2 | 2 | 14 / 2; 0/0; 2/21; 0 | 63 / 2; 0/0; 2/70; 0 |
| `mqtt.retain` | float64 | 4,716,821 / 2 | 2 | 14 / 2; 0/0; 2/21; 0 | 63 / 2; 0/0; 2/70; 0 |
| `mqtt.sub.qos` | float64 | 12,081,090 / 1 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.suback.qos` | float64 | 12,081,090 / 1 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.ver` | float64 | 12,077,887 / 1 | 2 | 17 / 2; 0/0; 2/21; 0 | 66 / 2; 0/0; 2/70; 0 |
| `mqtt.willmsg` | float64 | 12,081,179 / 0 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.willmsg_len` | float64 | 12,081,179 / 0 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.willtopic` | float64 | 12,081,179 / 0 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |
| `mqtt.willtopic_len` | float64 | 12,081,179 / 0 | 1 | 21 / 1; 0/0; 1/21; 0 | 70 / 1; 0/0; 1/70; 0 |

The table's raw exact-membership results explain why the current extraction
CSVs fail validation, but they overstate semantic novelty when the raw type is
different. For example, `tcp.len` has zero raw-string hits in both tests, yet
all observed values match saved categories after pandas numeric type inference.
The source type, extracted type, missing counts, distinct values, match
examples, and per-source breakdown are also available in the supporting
machine-readable files.

## Representative values and first-order diagnosis

The saved examples are representative categories, not the complete
vocabularies. Test A/B examples are raw strings from the extraction CSVs.
Complete example lists are in `feature_comparison.csv` and `summary.json`.

| Feature | Original source examples | Saved category examples | Test A / Test B extracted examples | First-order finding |
|---|---|---|---|---|
| `tcp.flags` | `0x00000002`, `0x00000012`, `0x00000010` | `0x00000002`, `0x00000004`, `0x00000010` | A: `0x0018`; B: `0x0002`, `0x0012`, `0x0010` | Hex formatting/width |
| `tcp.time_delta` | `0.0`, `1.2e-05`, `1e-05` | `-2e-06`, `0.0`, `1e-06` | A: `0.001333200`, `0.000931300`; B: `0.000000000`, `0.000097100` | Timing values remain unseen after numeric inference |
| `tcp.len` | `0`, `37`, `4` | `0`, `1`, `2` | A: `14`, `4`, `40`; B: `0`, `14`, `4` | Decimal string vs integer; observed values are in vocabulary |
| `mqtt.conack.flags` | `0x00000000` | `0`, `0x00000000` | A/B: `0x00`, `""` | Padded-hex formatting plus packet-specific absence |
| `mqtt.conack.flags.reserved` | `0.0` | `0.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conack.flags.sp` | `0.0` | `0.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conack.val` | `0.0`, `5.0` | `0.0`, `5.0` | A/B: `0`, `""` | Decimal string and absence |
| `mqtt.conflag.cleansess` | `1.0` | `0.0`, `1.0` | A/B: `True`, `""` | Boolean text and absence |
| `mqtt.conflag.passwd` | `0.0`, `1.0` | `0.0`, `1.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conflag.qos` | `0.0` | `0.0` | A/B: `0`, `""` | Decimal string and absence |
| `mqtt.conflag.reserved` | `0.0` | `0.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conflag.retain` | `0.0` | `0.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conflag.uname` | `0.0`, `1.0` | `0.0`, `1.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conflag.willflag` | `0.0` | `0.0` | A/B: `False`, `""` | Boolean text and absence |
| `mqtt.conflags` | `0x00000002`, `0x00000082`, `0x000000c2` | `0`, `0x00000002`, `0x00000082` | A/B: `0x02`, `""` | Padded-hex formatting and absence |
| `mqtt.dupflag` | `0.0`, `1.0` | `0.0`, `1.0` | A/B: `False`, `""` | Boolean text and packet-specific absence |
| `mqtt.hdrflags` | `0x00000010`, `0x00000020`, `0x00000082` | `0`, `0x00000010`, `0x00000020` | A: `0x10`, `0x20`, `0x30`; B also has `""` | Padded-hex formatting; B adds 49 non-MQTT records |
| `mqtt.kalive` | `60.0`, `65535.0`, `1.0` | `0.0`, `1.0`, `2.0` | A/B: `60`, `""` | Decimal string and CONNECT-only absence |
| `mqtt.len` | `35.0`, `2.0`, `10.0` | `0.0`, `2.0`, `3.0` | A: `12`, `2`, `38`; B also has `""` | Decimal string; B TCP-only rows lack MQTT length |
| `mqtt.msg` | `2d3432`, `32`, `30` | `0`, `24746f706963`, `2d31` | A/B: `4d51545447756172642074657374206d657373616765`, `54656d70657261747572653a203238` | Two payload values are unseen; empty field values are also present |
| `mqtt.msgid` | `2.0`, `3.0`, `5.0` | `0.0`, `1.0`, `2.0` | A/B: `""` | No packet identifier extracted; training nulls map to zero |
| `mqtt.msgtype` | `1.0`, `2.0`, `8.0` | `0.0`, `1.0`, `2.0` | A: `1`, `2`, `3`; B also has `""` | Decimal type codes; B has 49 records without MQTT dissection |
| `mqtt.proto_len` | `4.0` | `0.0`, `4.0` | A/B: `4`, `""` | Decimal string and CONNECT-only absence |
| `mqtt.protoname` | `MQTT` | `0`, `MQTT` | A/B: `MQTT`, `""` | `"MQTT"` matches exactly; only blank cells fail |
| `mqtt.qos` | `0.0`, `1.0` | `0.0`, `1.0` | A/B: `0`, `""` | Decimal string and packet-specific absence |
| `mqtt.retain` | `0.0`, `1.0` | `0.0`, `1.0` | A/B: `False`, `""` | Boolean text and packet-specific absence |
| `mqtt.sub.qos` | `0.0` | `0.0` | A/B: `""` | No SUBSCRIBE QoS value in this capture |
| `mqtt.suback.qos` | `0.0` | `0.0` | A/B: `""` | No SUBACK QoS value in this capture |
| `mqtt.ver` | `4.0` | `0.0`, `4.0` | A/B: `4`, `""` | Decimal string and CONNECT-only absence |
| `mqtt.willmsg` | No non-null source examples | `0.0` | A/B: `""` | No Will Message observed; source training column is all null |
| `mqtt.willmsg_len` | No non-null source examples | `0.0` | A/B: `""` | No Will Message length observed; source training column is all null |
| `mqtt.willtopic` | No non-null source examples | `0.0` | A/B: `""` | No Will Topic observed; source training column is all null |
| `mqtt.willtopic_len` | No non-null source examples | `0.0` | A/B: `""` | No Will Topic length observed; source training column is all null |

## Candidate representation conversions — not applied

| Candidate | Evidence and equivalence | Information loss / safety | Separate test suitability |
|---|---|---|---|
| Numeric decimal text to numeric scalars, e.g. `"60"` to `60.0`, `"14"` to integer `14`, `"1"` to message type `1.0` | The source manifest records numeric training dtypes. In the separate type-inference diagnostic, observed `tcp.len`, MQTT lengths, message-type codes, QoS, version and other decimal fields are found in the saved categories. This establishes equivalence for observed parseable values, not for arbitrary strings. | Exact decimal parsing of integer-valued fields preserves numeric value. Float conversion may not preserve every source character, but these are numeric model features and the original training reader uses numeric types. It is not safe to parse malformed or non-finite text as a valid value. | **Yes**, with field-specific strict parsing and comparison against saved categories in an isolated test. No production conversion was made. |
| Boolean text to numeric `0.0` / `1.0`, e.g. `"False"` / `"True"` | Source columns are `float64` with categories `0.0` and sometimes `1.0`. TShark emits Boolean-looking text. Pandas type inference recognized some of these as Boolean, but exact diagnostic outcomes vary between A and B for fields such as `mqtt.conflag.passwd`, `reserved`, `retain`, `uname`, and `willflag`; row composition/blank values can leave a string/object column. | Mapping a parsed Boolean to 0/1 is reversible for a genuine Boolean value. It is **not** safe to map arbitrary strings, and a true value remains out-of-vocabulary for features whose saved vocabulary contains only `0.0`. | **Yes**, as an explicit feature-aware parser with true/false/blank/invalid cases and exact encoder checks. Do not rely on generic dtype inference. |
| Zero-pad valid hexadecimal flag text to the saved spelling | Demonstrated same-integer examples include `tcp.flags` `0x0018` → saved `0x00000018`; `mqtt.conack.flags` `0x00` → `0x00000000`; `mqtt.conflags` `0x02` → `0x00000002`; and the observed `mqtt.hdrflags` bytes (`0x10`, `0x20`, `0x30`, `0xc0`, `0xd0`, `0xe0`) → corresponding padded saved strings. | For these byte/bit-field values, parsing and formatting to an existing vocabulary member preserves the represented integer/bits. Arbitrary malformed hex or a value with genuinely different bits must not be coerced. | **Yes**, field-scoped tests can verify parse validity, integer identity, and exact target category. No normalization was applied. |
| Decimal text timing to `float` | `tcp.time_delta` source and saved categories are `float64`; parsing removes the text-width difference. However, **17/21** A and **56/64** B distinct values remain unseen after the separate type-inference/null-fill comparison. The underlying per-stream timing observations differ from the training values. | Parsing alone does not lose numeric meaning, but rounding/quantization does lose temporal precision and can change categories. A prior six-decimal rounding probe matched only 18/21 A rows and was not an established export rule. | Parse-only can be tested; **rounding is not justified** without same-PCAP evidence of the original exporter’s exact timing rule. |
| Hex payload text to bytes and back | MQTTset source examples and TShark output are both hex-like payload representations, indicating the representation is plausibly bytes rendered as hex. The two observed nonempty PCAP payload strings are nevertheless absent from the saved 49,962-category vocabulary. | Valid hex decode/re-encode is lossless for bytes but does not make new content equal to a known saved payload. Mapping a novel payload to another category would lose information and is not justified. | Byte equivalence can be checked in a separate diagnostic; it does not solve model vocabulary membership. No payload was substituted. |
| Empty TShark cell to missing/null then training fill `0` | Training CSV blanks are parsed as pandas nulls and `fillna(0)` is explicit in the training script. The extractor intentionally writes empty fields as `""`, which the raw CSV parser preserves. Saved vocabulary examples often include numeric zero for fields whose training source values were null. | It may reproduce the documented training transformation only when the empty cell means “field absent.” It could conflate absence with an actual empty protocol value, particularly for payload-like fields. The user’s restriction against replacing empties was observed. | **Only after packet/field presence semantics are established**, test null parsing and fill against the frozen encoder in a disposable diagnostic. Do not fill blindly. |

## Missing MQTT fields and packet population

The original CSVs contain **4,469,419 null `mqtt.msgtype` values** among
12,081,179 rows. The same count appears for `mqtt.len` and `mqtt.hdrflags`,
indicating that the source training set contains substantial records without
those MQTT fields. Training reads blank CSV cells as null and then fills them
with zero.

In the PCAP experiment:

- Test A (`-Y mqtt`) has 21 records, all with `mqtt.msgtype`; it excludes the
  49 TCP-port records that Test B adds.
- Test B (`-Y tcp.port==1884`) has 70 records: 21 with MQTT message types and
  49 without. The experiment's TShark summary reports 49 records without the
  MQTT dissector / message type.
- In Test A, 17 records lack CONNECT and CONNACK-specific fields, consistent
  with those fields not occurring on the other MQTT packet types. All 21 lack
  SUBSCRIBE/SUBACK QoS and Will fields in this capture. These absences do not
  establish malformed MQTT packets.
- Test B's 49 undecoded records have empty MQTT columns because TShark did not
  expose MQTT dissection for them. The empty fields alone cannot distinguish
  a TCP handshake/ACK or other non-MQTT payload from malformed or truncated
  traffic. A frame-level decode inspection would be needed.
- The source CSVs represent absent fields as null on read; the current
  extraction CSVs represent them as literal empty strings. That is a confirmed
  representation difference. No empty value was replaced in this diagnostic.

Packet-type-specific absence is supported by the mix of extracted `mqtt.msgtype`
values (`1`, `2`, `3`, `12`, `13`, `14`) and which field columns are populated.
The exact historical source filter and treatment of frames that lack MQTT
dissection remain unknown.

## Findings and unresolved questions

### Supported by inspected data

1. `features.json` contains the exact 33 model features in the order used by
   the experiment. Both extracted CSVs use the same columns and order.
2. The saved category arrays in `preprocessing.joblib` and
   `frozen_pipeline.joblib` match exactly for all 33 features.
3. Full-source null counts, distinct counts, and dtypes are now recorded from
   the six CSV files, using their saved training dtype manifest.
4. All raw extracted values are strings and raw blank fields remain empty
   strings. Their exact membership results are in the feature table and
   supporting files.
5. Same-integer padded hexadecimal counterparts exist in the saved vocabulary
   for every observed flag value listed above. This establishes byte-value
   equivalence for those examples, not global equivalence for arbitrary input.
6. `tcp.len` and many decimal MQTT fields are matched by the saved categories
   after a separate type-inference/null-fill diagnostic. No values were
   written back or submitted for prediction.
7. Type inference on Boolean text varies with the two CSV populations. A and B
   differ on some fields, demonstrating why generic inference is not a stable
   conversion contract.
8. After pandas type inference, `tcp.time_delta` still has 17 unseen distinct
   values in A and 56 in B. `mqtt.msg` still has two unseen nonempty values in
   both files. Short hex flag representations also remain unmatched until
   explicitly reformatted.
9. Test B includes more TCP records, but both tests remain wholly
   record-incompatible under the actual raw representation.

### Not established from the available artifacts

- The original MQTTset PCAPs, original export command, TShark version,
  timestamp precision, display filter, field occurrence options, and exact
  missing-field handling are unavailable.
- Test B does not establish that the model's training rows were created using
  `tcp.port==1884`, nor does it reproduce the original packet population.
- The timing mismatches cannot yet be attributed to precision, stream
  initialization, capture point, packet ordering, TShark version, or different
  network events independently.
- The exact PCAP frame-level reason for each absent MQTT field cannot be
  established from blank CSV cells alone.
- The two payload values are unseen categories in the saved vocabulary, but
  the independent captures prevent a packet-by-packet comparison to determine
  whether the original exporter formatted them differently.
- None of these compatibility results evaluates attack detection. No
  prediction was attempted in this diagnostic.

## Recommended next controlled experiment

The most informative next step is to obtain one **original MQTTset PCAP and
its corresponding source CSV rows**, plus the original export configuration.
Use a short packet sequence spanning TCP setup, CONNECT, CONNACK, PUBLISH, and
packet types that omit CONNECT/CONNACK fields. Run the historical exporter if
available and current TShark 4.6.9 on the **same PCAP**. Align output by frame
number or packet identity and compare:

1. packet inclusion and filter behavior;
2. raw field spelling and pandas scalar dtype;
3. empty/null representation and fill behavior;
4. timing delta value and precision for each identical frame;
5. payload bytes and MQTT field occurrence.

Then test candidate conversions in a separate, non-production frame against
the saved encoder, with no fallback categories. If the original PCAP/exporter
cannot be obtained, use a controlled capture of each MQTT packet type to
document current TShark semantics, while explicitly recognizing that it
cannot reproduce the historical MQTTset export.

## Supporting files and final verification

Created under `results/phase_2c_detailed_diagnostic/`:

- `feature_comparison.csv` — one row per feature, including per-source dtypes,
  original null/distinct counts, saved vocabulary size/examples, Test A/B
  empty/distinct counts, exact found/unseen unique and row counts, raw
  examples, and the separate inferred-type comparison.
- `summary.json` — full per-feature and per-source details, exact discovered
  paths, dataset row counts, and A/B experiment summaries.

The diagnostic only read source, model, extractor, and prior report files.
It did not modify model files, category vocabularies, source datasets,
extractor, API, or existing reports. It did not normalize values, substitute
categories, or retrain the model.

The existing Python test suite was run after the diagnostic with:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

**Result: 55 passed, 1 deprecation warning in 7.38 seconds.** After pytest
reported success, its cleanup callback also printed an ignored
`PermissionError` while accessing
`C:\Users\ACER\AppData\Local\Temp\pytest-of-ACER\pytest-current`. It did not
change the test result; this is an environment cleanup limitation.
