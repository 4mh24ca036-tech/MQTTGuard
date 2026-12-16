# Phase 2D: Remaining Feature Incompatibility Investigation

## Executive summary

This is a read-only evidence investigation. It scanned all **12,081,179** original MQTTset rows and examined the Phase 2C Test A and Test B extracted CSVs. No prediction was made, no values were normalized, and no existing model or pipeline file was modified.

- The model manifest records `tcp.time_delta` as `float64` after `fillna(0)` in all six sources. The full-source scan found 23,393 distinct numeric values, min -2e-06, max 60.001888 seconds, mean 0.5010468883243099, median 7.3e-05. Test A and B have 21 and 64 unique values; Phase 2C matched only 4/21 and 12/70 exact numeric categories without rounding.
- Original MQTT fields use blank CSV cells parsed as pandas nulls. Training then applies `fillna(0)`. TShark extraction preserves blank cells as empty strings. The source has 4,469,419 missing `mqtt.msgtype` cells; Test B has 49 rows with no message type, while Test A's `-Y mqtt` output has none.
- The manifest's post-fill dtype for `mqtt.msg` is `object` in payload-bearing sources and `float64` in files with no non-null payload values; raw CSV parser dtypes were not recorded. The source contains 49,961 distinct non-null payload values and 4,716,821 null/empty cells. The saved model uses exact category membership; both nonempty Test A/B payloads are new categories.

## Scope, files, and limits

Phase 2C inputs were read from `C:\MQTTGuard\experiments\phase_2c_representation_probe\PHASE_2C_REPRESENTATION_PROBE_REPORT.md`, `C:\MQTTGuard\experiments\phase_2c_representation_probe\representation_probe.py`, and `C:\MQTTGuard\experiments\phase_2c_representation_probe\representation_probe_summary.json`. Original sources, features, training manifest, and training/preprocessing implementation are listed in `phase_2d_summary.json`.

The project contains the user-provided `mqttguard_test.pcap` but no original MQTTset PCAPs or historical exporter script/command. Accordingly, same-packet timing, payload, and missing-field behavior cannot be compared with the source CSVs.

## Investigation A — `tcp.time_delta`

### Full original source statistics

| Source CSV | Label | Rows | Manifest dtype (after fillna) | Nulls | Unique numeric values | Min (s) | Max (s) | Mean (s) | Median (s) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| `legitimate_1w.csv` | legitimate | 11,915,716 | float64 | 0 | 16,232 | 0.0 | 60.001888 | 0.5078185146061721 | 7.5e-05 |
| `slowite.csv` | slowite | 9,202 | float64 | 0 | 1,860 | 0.0 | 0.204933 | 0.007857234514236035 | 9.1e-05 |
| `malaria.csv` | dos | 130,223 | float64 | 0 | 5,122 | 0.0 | 9.051672 | 0.01216016125415633 | 3e-06 |
| `malformed.csv` | malformed | 10,924 | float64 | 0 | 2,655 | 0.0 | 11.276017 | 0.024580016752105457 | 0.000136 |
| `flood.csv` | flood | 613 | float64 | 0 | 160 | -2e-06 | 2.876853 | 0.33834962969004895 | 1.7e-05 |
| `bruteforce.csv` | bruteforce | 14,501 | float64 | 0 | 2,811 | 0.0 | 11.003791 | 0.0058058253223915585 | 0.000133 |

Combined: 12,081,179 numeric observations; 23,393 distinct values; range -2e-06 to 60.001888 s; mean 0.5010468883243099 s; median 7.3e-05 s.

Written decimal-place distribution is based on the CSV text before numeric parsing (including scientific notation): `{"9": 12081179}`.

Magnitude distribution uses absolute delta: `{"less_than_or_equal_1us": 67761, "greater_1us_to_100us": 7061906, "greater_100us_to_1ms": 1759728, "greater_1ms_to_10ms": 13153, "greater_10ms_to_1s": 2436783, "at_least_1s": 741848}`.

Representative source values: `0.000003000`, `0.000004000`, `0.000002000`, `0.000000000`, `0.000010000`, `0.000009000`, `0.000001000`, `0.000000000`, `0.000003000`, `0.000000000`, `0.000001000`, `0.000002000`.

| Dataset/capture | Rows | Null/empty | Unique numeric values | Min (s) | Max (s) | Mean (s) | Median (s) | Representative raw spellings |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Test A (`-Y mqtt`) | 21 | 0 | 21 | 0.0 | 27.0287388 | 2.0510743952380954 | 0.0002171 | `0.001333200`, `0.000931300`, `0.000132500`, `0.000024300`, `0.000000000` |
| Test B (`tcp.port==1884`) | 70 | 0 | 64 | 0.0 | 27.0287388 | 0.6153711514285715 | 3.325e-05 | `0.000000000`, `0.000097100`, `0.000043000`, `0.001333200`, `0.000028400` |

### Meaning and reproducibility

The installed TShark 4.6.9 field registry reports `tcp.time_delta` as `FT_RELATIVE_TIME` and describes it as “Time delta from previous frame in this TCP stream.” This is a relative time to the preceding frame in the TCP stream, not the preceding row after a display filter. The prior Phase 2B frame inspection found TCP setup frames before the first MQTT packet and showed the first emitted MQTT frame's delta was relative to that stream sequence.

**Confirmed:** the current TShark field definition is stream-frame relative time; all six original training columns are manifested as `float64` after training's `fillna(0)` and before category encoding; the full source has 23,393 distinct values; the Phase 2C exact category diagnostic found many capture values outside that vocabulary without rounding.

**Reasonable explanations, not proven:** values may differ because the independent captures have different timestamps, packet order, stream context, capture points, dropped packets, or reassembled traffic. TShark version, precision settings, and export behavior may also differ. A display filter changes emitted rows but does not redefine what “previous frame in this TCP stream” means.

**Unknown:** whether the MQTTset CSVs were extracted with the same field version/settings and what exact source PCAP timestamps and stream boundaries produced each row. Reproducing timing exactly requires at minimum the original PCAPs and extraction settings; same-PCAP output comparison is necessary to separate exporter differences from capture differences. No rounding, truncation, or quantization was performed.

## Investigation B — MQTT missing fields

### Original CSV missing-value representation and preprocessing

In the original CSVs, blank cells parse as pandas null values. The training script uses `pd.read_csv(..., low_memory=False)`, then `fillna(0)`, and category-encodes the resulting values. Thus missing fields become numeric zero in the training matrix. This does not prove an original blank meant protocol zero; it is the documented preprocessing rule. Current extraction uses `dtype=str`, `keep_default_na=False`, preserving absent fields as `""`; it does not perform the same null conversion. Dtypes in the model manifest are recorded after `fillna(0)` and before category encoding; they are not raw CSV parser dtypes.

The complete-source `mqtt.msgtype` count is 4,469,419 missing of 12,081,179 rows. Original packet type counts are shown in the JSON summary; an explicit missing message type is a separate `<missing>` group.

### Empirical feature presence by packet type

Counts are observed in the CSVs, not universal protocol rules. A row is present when the parsed source cell is non-null; in the PCAP CSV it is present when the raw cell is non-empty. Packet type names are standard MQTT control-packet names; `AUTH` is type 15.

| Feature | MQTTset packet types with present values (present / rows) | Test A present types | Test B present types |
|---|---|---|---|
| `mqtt.conack.flags` | CONNACK: 3292/3292 | CONNACK: 4/4 | CONNACK: 4/4 |
| `mqtt.conack.flags.reserved` | CONNACK: 3292/3292 | CONNACK: 4/4 | CONNACK: 4/4 |
| `mqtt.conack.flags.sp` | CONNACK: 3292/3292 | CONNACK: 4/4 | CONNACK: 4/4 |
| `mqtt.conack.val` | CONNACK: 3292/3292 | CONNACK: 4/4 | CONNACK: 4/4 |
| `mqtt.conflag.cleansess` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.passwd` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.qos` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.reserved` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.retain` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.uname` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflag.willflag` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.conflags` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.dupflag` | PINGREQ: 3/100853, PUBLISH: 7364355/7364355 | PUBLISH: 7/7 | PUBLISH: 7/7 |
| `mqtt.hdrflags` | CONNECT: 3292/3292, PINGREQ: 100853/100853, PINGRESP: 100853/100853, DISCONNECT: 18/18, CONNACK: 3292/3292, PUBLISH: 7364355/7364355, PUBACK: 38880/38880, PUBREC: 39/39, SUBSCRIBE: 89/89, SUBACK: 89/89 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 |
| `mqtt.kalive` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.len` | CONNECT: 3292/3292, PINGREQ: 100853/100853, PINGRESP: 100853/100853, DISCONNECT: 18/18, CONNACK: 3292/3292, PUBLISH: 7364355/7364355, PUBACK: 38880/38880, PUBREC: 39/39, SUBSCRIBE: 89/89, SUBACK: 89/89 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 |
| `mqtt.msg` | PINGREQ: 3/100853, PUBLISH: 7364355/7364355 | PUBLISH: 7/7 | PUBLISH: 7/7 |
| `mqtt.msgid` | PUBLISH: 54470/7364355, PUBACK: 38880/38880, PUBREC: 39/39, SUBSCRIBE: 89/89, SUBACK: 89/89 | — | — |
| `mqtt.msgtype` | CONNECT: 3292/3292, PINGREQ: 100853/100853, PINGRESP: 100853/100853, DISCONNECT: 18/18, CONNACK: 3292/3292, PUBLISH: 7364355/7364355, PUBACK: 38880/38880, PUBREC: 39/39, SUBSCRIBE: 89/89, SUBACK: 89/89 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 | CONNECT: 4/4, PINGREQ: 1/1, PINGRESP: 1/1, DISCONNECT: 4/4, CONNACK: 4/4, PUBLISH: 7/7 |
| `mqtt.proto_len` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.protoname` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.qos` | PINGREQ: 3/100853, PUBLISH: 7364355/7364355 | PUBLISH: 7/7 | PUBLISH: 7/7 |
| `mqtt.retain` | PINGREQ: 3/100853, PUBLISH: 7364355/7364355 | PUBLISH: 7/7 | PUBLISH: 7/7 |
| `mqtt.sub.qos` | SUBSCRIBE: 89/89 | — | — |
| `mqtt.suback.qos` | SUBACK: 89/89 | — | — |
| `mqtt.ver` | CONNECT: 3292/3292 | CONNECT: 4/4 | CONNECT: 4/4 |
| `mqtt.willmsg` | none | — | — |
| `mqtt.willmsg_len` | none | — | — |
| `mqtt.willtopic` | none | — | — |
| `mqtt.willtopic_len` | none | — | — |

In general, the observed source data supports CONNECT fields on message type 1, CONNACK fields on type 2, publish payload/QoS fields on type 3, subscription QoS fields on types 8/9, and header/type fields on decoded MQTT packets. The exact presence counts (including exceptions and missing message types) are in `phase_2d_summary.json`; no absent field was filled during this investigation.

### Test filters and interpretation of empty values

Test A uses display filter `mqtt` and contains 21 rows, all with decoded `mqtt.msgtype`. Test B uses `tcp.port==1884` and contains 70 rows, including 49 with no decoded message type. Test A therefore excludes TCP frames not dissected as MQTT; Test B retains them, which creates additional empty MQTT columns. Neither filter is established as the historical MQTTset export filter.

Packet-specific fields have expected absences when their control packet does not carry them. For example, CONNECT metadata (`mqtt.conflag.*`, `mqtt.kalive`, protocol name/version) is normally associated with CONNECT; CONNACK fields with CONNACK; `mqtt.sub.qos` with SUBSCRIBE; `mqtt.suback.qos` with SUBACK; and message payload with PUBLISH. `mqtt.msgid` depends on packet type and QoS. These are semantic expectations; exact observed presence is tabulated above.

The four `mqtt.will*` fields are empty in every source row. This shows that the CSVs provide no non-null Will-field examples; it does not establish whether the captures lacked Will CONNECT packets or the historical exporter omitted those fields.

An empty cell does **not** by itself distinguish a packet that does not define the field from a dissector omission, an undecoded/non-MQTT TCP frame, malformed/truncated traffic, or an export option that omitted a value. The packet-type presence table establishes association in these CSVs, not the cause for each empty cell. Frame-level dissection of the current PCAP can explain this capture; original PCAPs are needed to explain training-side packet contents.

## Investigation C — `mqtt.msg` payload

| Source | Label | Training manifest dtype (after fillna) | Rows | Null/empty | Non-null payload rows | Distinct non-null payload values |
|---|---|---|---:|---:|---:|---:|
| `legitimate_1w.csv` | legitimate | object | 11,915,716 | 4,607,919 | 7,307,797 | 505 |
| `slowite.csv` | slowite | float64 | 9,202 | 9,202 | 0 | 0 |
| `malaria.csv` | dos | object | 130,223 | 75,792 | 54,431 | 49,366 |
| `malformed.csv` | malformed | object | 10,924 | 9,147 | 1,777 | 85 |
| `flood.csv` | flood | object | 613 | 315 | 298 | 81 |
| `bruteforce.csv` | bruteforce | object | 14,501 | 14,446 | 55 | 16 |

Across the six source files, there are 49,961 distinct non-null payload values, 4,716,821 null/empty rows and 49,962 saved model categories; numeric zero is present in that vocabulary. Representative frequent original values:

| Original `mqtt.msg` example | Rows | Labels observed | Conditional hex interpretation (not established for historical export) |
|---|---:|---|---|
| `30` | 2,841,442 | legitimate: 2841430, malformed: 12 | 1 bytes; UTF-8 `0` |
| `31` | 1,626,137 | legitimate: 1626135, malformed: 2 | 1 bytes; UTF-8 `1` |
| `32` | 1,618,316 | legitimate: 1618310, malformed: 6 | 1 bytes; UTF-8 `2` |
| `3331` | 3,067 | legitimate: 3067 | 2 bytes; UTF-8 `31` |
| `34` | 3,035 | legitimate: 3035 | 1 bytes; UTF-8 `4` |
| `3232` | 3,014 | legitimate: 3014 | 2 bytes; UTF-8 `22` |
| `3633` | 2,970 | legitimate: 2965, flood: 5 | 2 bytes; UTF-8 `63` |
| `3931` | 2,968 | legitimate: 2966, flood: 2 | 2 bytes; UTF-8 `91` |
| `3332` | 2,961 | legitimate: 2959, flood: 2 | 2 bytes; UTF-8 `32` |
| `3838` | 2,955 | legitimate: 2955 | 2 bytes; UTF-8 `88` |

The original examples are shown as raw CSV strings. Some may happen to be valid hexadecimal, but that alone does not establish their historical encoding. The current TShark registry describes `mqtt.msg` as `FT_BYTES`. Phase 2B/2C inspection decoded the two capture payload examples as UTF-8 `MQTTGuard test message` and `Temperature: 28`; the extracted CSV itself retains the bytes as hexadecimal text. No evidence shows that UTF-8 decoding, escaping, or a different display format would turn these distinct bytes into a known source payload.

Of the 49,961 distinct source payload strings, 49,869 occur in one class only and 92 are observed in more than one class. Per-class most frequent payloads and class distributions are in the JSON summary. This is descriptive source association, not proof of predictive importance; the category encoder represents payloads by exact category IDs and rejects any unseen payload.

This is a substantial generalization risk: new MQTT payload content is likely to be novel under an exact 49,962-category vocabulary. The current model may reject new payload values before classification. This report does not remove the field, modify the vocabulary, or test a substitute.

## Investigation D — original extraction pipeline

| Topic | Confirmed evidence | Unknown / limitation |
|---|---|---|
| Tool family | MQTTset source columns match Wireshark/TShark field names; project papers/reports and project extraction docs identify TShark as the feature source/tool family. Current extractor is explicitly TShark-based. | Exact historical MQTTset TShark version and command are not recorded in the available project files. |
| Current TShark version | Test A/B metadata record TShark 4.6.9; installed field registry was inspected at 4.6.9. | This says nothing about the version used to create MQTTset. |
| Current field export | Current project extractor uses `-T fields`, a header, comma separator, double-quote quoting and one `-e` per feature; it preserves strings and empty fields. | The original dataset exporter’s `-T`, `-E`, `-e`, occurrence, aggregation, and separator options were not found. |
| Current filters | Test A is `-Y mqtt`; Test B is `-Y tcp.port==1884`; both use decode-as `tcp.port==1884,mqtt` per experiment record. | Historical MQTTset display filter and row-selection rules are unknown. Neither test is claimed to reproduce them. |
| Timing settings | Current field is stream-relative `tcp.time_delta`; original training dtype is float64. | Capture timestamp precision, original capture point, stream assignment, ordering, and any historical rounding/export setting are not documented. |
| Original PCAPs/scripts | `data/Data/CSV/` contains the six source CSVs; project search found no original MQTTset PCAP or source exporter script. The project’s `mqttguard_test.pcap` is the current independent test capture. | The original PCAPs and exact CSV-to-frame alignment are needed for direct comparison. |

The current `FEATURE_EXTRACTION_README.md` and `src/README.md` document MQTTGuard's present extractor, not necessarily the historical MQTTset export. The source dataset's TShark lineage is consistent with field names and project references, but missing original commands/settings must not be invented.

## Confirmed facts vs. explanations

### Confirmed

- The full training data is six CSV files, with row counts and labels in the model manifest; all were scanned read-only.
- `tcp.time_delta` is `float64` in all six training manifests and is documented by the installed TShark registry as previous-frame delta within a TCP stream.
- Training preprocessing fills pandas nulls with numeric zero before frozen category encoding. The extractor preserves missing cells as empty strings.
- Test A and Test B differ in packet population; B includes records with empty `mqtt.msgtype` that are not in A.
- `mqtt.msg` is a bytes field according to the installed TShark registry; the current extraction output is hex text; saved encoder category lookup is exact.
- The original MQTTset PCAPs and exact historical export settings were not located in the project.

### Reasonable but unproven explanations

- Timing differences likely reflect independent capture timelines and potentially different stream history, ordering, capture points, packet drops, or precision settings.
- Empty MQTT fields often correspond to packet types that do not contain the field, but each empty cannot be attributed without frame-level dissection context.
- Payload content in a new capture is likely to differ from the training corpus; exact category encoding makes that a generalization barrier, not a byte-format issue.

## Additional evidence required

1. Obtain original MQTTset PCAP(s), ideally with matching source CSV and frame numbers.
2. Obtain the original exporter script/command, TShark version, decode-as settings, display filter, field occurrence options, timestamp resolution, and CSV NA policy.
3. Re-run the historical and current TShark configurations on the same original PCAP and align fields per frame, especially `tcp.time_delta`, `mqtt.msg`, `mqtt.msgtype`, and missing fields.
4. Inspect the 49 Test B records with no MQTT message type directly in TShark dissection details to distinguish setup/control TCP frames, non-MQTT data, and malformed/truncated packets.
5. If payload/class association matters, evaluate it on a proper held-out split with leakage controls; raw category frequency is not a substitute for feature importance or generalization testing.

## Recommendations by unresolved feature

| Feature | Reproducible safely with current extraction? | Original PCAP/config needed? | Future preprocessing redesign? | Risk for unseen live traffic |
|---|---|---|---|---|
| `tcp.time_delta` | The current field can be extracted, but exact training categories cannot be reliably reproduced across independent captures. Do not round or substitute. | **Yes** to establish historical precision and same-frame semantics; original PCAP/config is the strongest next evidence. | Likely needed if exact float categories are retained as a categorical feature; continuous numeric handling may generalize better but requires a new model evaluation. | High: new stream timing values are likely outside a finite exact vocabulary. |
| Missing MQTT-specific fields | Current extraction can preserve the absent field, but safely matching training behavior requires determining whether blank means field-inapplicable, undecoded, malformed, or export omission. | Needed to reproduce original packet population and source missing conventions; current PCAP frame dissection can explain this capture only. | Possibly: explicit missingness / applicability semantics may be preferable to treating all absence as zero, but this changes preprocessing and requires evaluation. | Medium-high: packet types naturally omit many fields; inconsistent handling causes rejection or misleading semantics. |
| `mqtt.msg` | Current extractor can export payload bytes, but cannot ensure new payload text is an existing exact category. | Original paired PCAPs/config help distinguish representation from content; new payloads remain novel regardless. | Likely required if the system must accept arbitrary new payloads (e.g. payload-derived features, byte/text representation with principled unknown handling) and entails a new model version. | Very high: exact high-cardinality payload categories will reject ordinary novel messages. |

## Artifacts and verification

New artifacts are limited to this directory: `phase_2d_investigation.py`, `test_phase_2d_investigation.py`, `PHASE_2D_INVESTIGATION_REPORT.md`, and `phase_2d_summary.json`.

The investigation is read-only with respect to the model, preprocessing, source CSVs, extractor, API, dashboard, and prior reports. It does not retrain, normalize, or run prediction tests.
