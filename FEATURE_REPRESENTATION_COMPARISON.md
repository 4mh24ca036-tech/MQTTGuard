# MQTTset vs. TShark PCAP Feature Representation

## Executive findings

The 33 feature names and order match, and both datasets use Wireshark/TShark
field names. That does **not** make the model inputs equivalent:

1. **The packet populations differ.** MQTTset CSV rows include TCP frames that
   have no decoded MQTT message type. In the first 500 rows of the six source
   CSVs, `mqtt.msgtype` is missing in 220/500 legitimate, 428/500 slowite,
   150/500 DoS (`malaria`), 331/500 malformed, 252/500 flood, and 400/500
   bruteforce rows. The first 12 legitimate rows are TCP handshake frames
   (`tcp.flags` SYN/SYN-ACK/ACK, `tcp.len=0`, no `mqtt.msgtype`). The current
   extractor's default `-Y mqtt` excludes those packets; the 21-record PCAP
   output contains MQTT frames only. This is a material training/inference
   population mismatch, not a feature-column parsing bug.
2. **Raw field formatting/types differ.** The current extractor writes every
   TShark field as a CSV string and preserves absent fields as `""`. Training
   loads the original CSV with pandas type inference (`low_memory=False`),
   then replaces parsed nulls with numeric zero. For example, numeric MQTT
   fields are strings such as `"4"` in the extracted CSV but floats/integers in
   training; boolean fields are `"False"`/`"True"` strings instead of inferred
   numeric 0/1 values; blank fields remain empty strings rather than nulls.
3. **Several hexadecimal strings are representation-only differences.** Every
   nonempty captured value checked for `tcp.flags`, `mqtt.conack.flags`,
   `mqtt.conflags`, and `mqtt.hdrflags` has the same parsed integer as a
   zero-padded string category in the saved vocabulary. For example,
   `0x0018` and `0x00000018` both parse to integer 24. This proves these
   particular observations can be reformatted to the existing vocabulary
   without changing the byte value; no such normalization was implemented.
4. **Timing and payloads are not safely fixed by formatting alone.**
   `tcp.time_delta` is a per-TCP-stream time delta. The PCAP has 21 unique
   values; rounding them to six decimals yields 20 unique values, and only
   18/21 rounded rows match an existing timing category. The two distinct
   nonempty PCAP MQTT payload values have zero exact matches in the saved
   `mqtt.msg` vocabulary. No arbitrary rounding, nearest-category mapping, or
   payload fallback is justified.

The six original CSVs are from separate MQTTset capture files, not a matching
capture of the 21 MQTTGuard packets. Thus differences in timing, message
payloads, and attack traffic are comparisons of examples/vocabularies, not
packet-for-packet discrepancies. This report does not establish that the model
will correctly classify any live or attack traffic.

## Scope and evidence

Inspected:

- The six source files in `data/Data/CSV/`.
- The 21-row output `results/pcap_validation_20261108_1852/mqttguard_test_features.csv`.
- `models/rf_baseline_seed7/20261015_151127/features.json`,
  `preprocessing.joblib`, `preprocessing.py`, `dataset_manifest.json`, and
  `run_config.json`.
- `src/feature_extractor.py` and the existing model-compatibility report.
- The locally installed TShark 4.6.9 field registry and a direct decode of the
  PCAP on TCP port 1884.

For manageable source inspection, I read the first 500 rows (all 33 retained
features) of each source CSV. The complete-file dtypes below come from the
training run's `dataset_manifest.json`, which records each source column's
inferred dtype after reading with `low_memory=False` and before category
conversion. The displayed source examples are examples in those inspected
rows, not a claim that the first 500 rows represent the full dataset.

`data/Data/` contains `CSV/` and `FINAL_CSV/`, but not the original PCAP
subfolder or a source-export script. The MQTTset Kaggle dataset page says its
repository has separate raw-PCAP and CSV folders and that the CSV features
were extracted from PCAP using TShark. It does not record the TShark version,
exact command, display filter, field-output settings, or timestamp precision.
Therefore the exact historical extraction configuration cannot be established
from this checkout.

The model training script selects the 33 fields in `features.json`, reads with
`low_memory=False`, runs `fillna(0)`, and casts fields to pandas categories.
The frozen encoder performs the same null-to-zero fill and then rejects any
value not exactly represented by a saved category. It does not parse numeric
strings, decode hex strings, coerce boolean strings, or handle unknown
categories.

The current extractor uses TShark `-T fields`, the `-e` values in feature
order, optional `-d tcp.port==1884,mqtt`, and default display filter `-Y mqtt`.
Its parser uses `dtype=str`, disables default NA conversion, and preserves
empty cells. This keeps extraction output inspectable but means its CSV is not
yet in the scalar/null representation used by the training reader.

## Representative source rows

Rows below are selected from the first 500 data rows of each source: the first
row for each of MQTT message types 1 (CONNECT), 2 (CONNACK), and 3 (PUBLISH)
found in that sample. “CSV row” counts the header as row 1. Slowite and
bruteforce did not have a type-3 row in their first 500 data rows. `NaN` is
what pandas inferred for an empty source CSV cell; these missing values are
filled with `0` later during training.

| Source CSV | Representative row/type | `tcp.flags` | `tcp.time_delta` | `tcp.len` | MQTT flag example | `mqtt.hdrflags` | `mqtt.msg` |
|---|---|---|---:|---:|---|---|---|
| `legitimate_1w.csv` | 32 / CONNECT | `0x00000018` | 0.080625 | 37 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `legitimate_1w.csv` | 38 / CONNACK | `0x00000018` | 0.000043 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |
| `legitimate_1w.csv` | 100 / PUBLISH | `0x00000018` | 1.051763 | 18 | — | `0x00000030` | `2d3432` |
| `slowite.csv` | 144 / CONNECT | `0x00000018` | 0.000470 | 2 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `slowite.csv` | 150 / CONNACK | `0x00000018` | 0.000051 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |
| `malaria.csv` | 22 / CONNECT | `0x00000018` | 0.000426 | 50 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `malaria.csv` | 54 / CONNACK | `0x00000018` | 0.001603 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |
| `malaria.csv` | 92 / PUBLISH | `0x00000018` | 1.755239 | 161 | — | `0x00000032` | `644261383230...` (hex payload) |
| `malformed.csv` | 5 / CONNECT | `0x00000018` | 0.000302 | 14 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `malformed.csv` | 6 / CONNACK | `0x00000018` | 0.002068 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |
| `malformed.csv` | 13 / PUBLISH | `0x00000010` | 0.000625 | 1460 | — | `0x00000031` | `6d6f737175...` (hex payload) |
| `flood.csv` | 5 / CONNECT | `0x00000018` | 0.005738 | 37 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `flood.csv` | 7 / CONNACK | `0x00000018` | 0.000038 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |
| `flood.csv` | 9 / PUBLISH | `0x00000018` | 0.956972 | 32760 | — | `0x00000030` | `2d3432` |
| `bruteforce.csv` | 5 / CONNECT | `0x00000018` | 0.000300 | 14 | `mqtt.conflags=0x00000002` | `0x00000010` | NaN |
| `bruteforce.csv` | 6 / CONNACK | `0x00000018` | 0.001360 | 4 | `mqtt.conack.flags=0x00000000` | `0x00000020` | NaN |

These are real rows selected from the present CSV files, but are only
representative examples; they are not paired with the MQTTGuard capture. The
first 12 rows of `legitimate_1w.csv` further show `tcp.flags` values
`0x00000002`, `0x00000012`, and `0x00000010`, all with `tcp.len=0` and a
missing `mqtt.msgtype`, consistent with TCP connection setup frames.

## Per-feature comparison

Original dtype is the full-source dtype recorded by the saved training
manifest. Original examples are from the inspected source rows (empty cells
are shown as `NaN`); extracted examples are raw strings from the PCAP CSV
(empty fields are `""`). Saved-category examples show the first values in the
actual frozen vocabulary and may include the training fill sentinel `0`.
“Assessment” describes the evidence, not an implemented conversion.

| Feature | Original CSV dtype | Original source examples | Extracted PCAP examples | Saved category examples | Assessment |
|---|---|---|---|---|---|
| `tcp.flags` | object (all six) | `0x00000002`, `0x00000012`, `0x00000018` | `0x0018` | `0x00000002`, `0x00000004`, `0x00000010` | Hex width differs. Each nonempty capture value has an exact integer-equivalent saved hex spelling; representation-only candidate. |
| `tcp.time_delta` | float64 (all six) | `0.0`, `1.2e-05`, `0.018431` | `0.001333200`, `0.000931300`, `0.000132500` | `-2e-06`, `0.0`, `1e-06` | Same TShark time-delta field, but capture timing values and observed precision differ; not safe to round or substitute. |
| `tcp.len` | int64 (all six) | `0`, `37`, `50` | `"14"`, `"4"`, `"40"` | `0`, `1`, `2` | Numeric value is directly parseable; raw extracted string is a type mismatch. Present values checked against vocab were seen. |
| `mqtt.conack.flags` | object (all six) | `NaN`, `0x00000000` | `""`, `0x00` | `0`, `0x00000000` | TShark unsigned byte; padding differs, and empty means field absent on non-CONNACK packets. Explicit `0x00` maps to saved hex zero. |
| `mqtt.conack.flags.reserved` | float64 (all six) | `NaN`, `0.0` | `""`, `False` | `0.0` | Boolean display string vs numeric float, plus packet-specific absence. `False` is a zero state; empty should remain missing until training-equivalent fill. |
| `mqtt.conack.flags.sp` | float64 (all six) | `NaN`, `0.0` | `""`, `False` | `0.0` | Same absent-field and Boolean-vs-number distinction; only zero is in the saved vocabulary. |
| `mqtt.conack.val` | float64 (all six) | `NaN`, `0.0`, `5.0` | `""`, `"0"` | `0.0`, `5.0` | Numeric string vs numeric scalar; blank is absent outside CONNACK. |
| `mqtt.conflag.cleansess` | float64 (all six) | `NaN`, `1.0` | `True`, `""` | `0.0`, `1.0` | TShark Boolean vs numeric categorical value; true/false mapping is semantically direct, while blank remains missing outside CONNECT. |
| `mqtt.conflag.passwd` | float64 (all six) | `NaN`, `0.0` | `False`, `""` | `0.0`, `1.0` | Boolean vs numeric; absent outside CONNECT. |
| `mqtt.conflag.qos` | float64 (all six) | `NaN`, `0.0` | `"0"`, `""` | `0.0` | Numeric string and absent-field mismatch; only zero is saved. |
| `mqtt.conflag.reserved` | float64 (all six) | `NaN`, `0.0` | `False`, `""` | `0.0` | Boolean vs numeric; only false/zero is saved. A true value would remain unsupported. |
| `mqtt.conflag.retain` | float64 (all six) | `NaN`, `0.0` | `False`, `""` | `0.0` | Boolean vs numeric, plus CONNECT-only absence. |
| `mqtt.conflag.uname` | float64 (all six) | `NaN`, `0.0` | `False`, `""` | `0.0`, `1.0` | Boolean vs numeric, plus CONNECT-only absence. |
| `mqtt.conflag.willflag` | float64 (all six) | `NaN`, `0.0` | `False`, `""` | `0.0` | Boolean vs numeric; only false/zero is saved. |
| `mqtt.conflags` | object (all six) | `NaN`, `0x00000002` | `0x02`, `""` | `0`, `0x00000002`, `0x00000082` | Hex width differs; all observed nonempty capture values map exactly to saved hex categories. Blank is absent outside CONNECT. |
| `mqtt.dupflag` | float64 (all six) | `NaN`, `0.0` | `""`, `False` | `0.0`, `1.0` | Boolean-vs-number representation; absent on packet types without this field. |
| `mqtt.hdrflags` | object (all six) | `NaN`, `0x00000010`, `0x00000020` | `0x10`, `0x20`, `0x30` | `0`, `0x00000010`, `0x00000020` | All six nonempty capture byte values map numerically to saved padded hex spellings. Representation-only candidate. |
| `mqtt.kalive` | float64 (all six) | `NaN`, `60.0`, `65535.0` | `"60"`, `""` | `0.0`, `1.0`, `2.0` | Numeric string vs numeric scalar; empty outside CONNECT. Values in the inferred numeric PCAP representation matched saved categories. |
| `mqtt.len` | float64 (all six) | `NaN`, `35.0`, `30.0` | `"12"`, `"2"`, `"38"` | `0.0`, `2.0`, `3.0` | Numeric string vs numeric scalar; values in the inferred numeric PCAP representation matched saved categories. |
| `mqtt.msg` | object in legitimate/DoS/malformed/flood; float64 in slowite/bruteforce | `NaN`, `2d3432`, `6d6f7371756974746f...` | `""`, `4d5154544775617264...`, `54656d706572617475...` | `0`, `24746f706963`, `2d31` | TShark field is bytes rendered as hex. PCAP has two nonempty byte strings; neither is an exact saved category. This is genuinely new payload content, not a width-format issue. |
| `mqtt.msgid` | float64 (all six) | `NaN`, `2.0`, `1.0` | `""` | `0.0`, `1.0`, `2.0` | All 21 selected rows have no message ID; packet types/QoS need not carry one. Blank-vs-fill representation plus different packet mix. |
| `mqtt.msgtype` | float64 (all six) | `NaN`, `1.0`, `2.0`, `3.0` | `"1"`, `"2"`, `"3"` | `0.0`, `1.0`, `2.0` | Decimal numeric string vs numeric scalar. More importantly, source data includes many non-MQTT frames with no type; current filter excludes those rows. |
| `mqtt.proto_len` | float64 (all six) | `NaN`, `4.0` | `"4"`, `""` | `0.0`, `4.0` | Numeric string vs numeric scalar; present on CONNECT, absent on other packet types. |
| `mqtt.protoname` | object (all six) | `NaN`, `MQTT` | `MQTT`, `""` | `0`, `MQTT` | Present value representation matches; empty is packet-specific absence and training fill becomes numeric zero. |
| `mqtt.qos` | float64 (all six) | `NaN`, `0.0`, `1.0` | `""`, `"0"` | `0.0`, `1.0` | Numeric string vs numeric scalar; absent on packet types without QoS. |
| `mqtt.retain` | float64 (all six) | `NaN`, `0.0`, `1.0` | `""`, `False` | `0.0`, `1.0` | Boolean vs numeric for the field value, plus packet-specific blank. |
| `mqtt.sub.qos` | float64 (all six) | `NaN`, `0.0` | `""` | `0.0` | All extracted rows lack this field; no SUBSCRIBE packet appears in the 21-row output. Missing/fill semantics, not CSV column shift. |
| `mqtt.suback.qos` | float64 (all six) | `NaN`, `0.0` | `""` | `0.0` | All extracted rows lack this field; no SUBACK packet appears in the 21-row output. |
| `mqtt.ver` | float64 (all six) | `NaN`, `4.0` | `"4"`, `""` | `0.0`, `4.0` | Numeric string vs numeric scalar; field is present on CONNECT and absent elsewhere. |
| `mqtt.willmsg` | float64 (all six) | `NaN` in inspected rows | `""` | `0.0` | Will message absent in this capture; an empty field is not the same raw value as the training fill sentinel. |
| `mqtt.willmsg_len` | float64 (all six) | `NaN` in inspected rows | `""` | `0.0` | Will length absent in this capture; missing/fill distinction. |
| `mqtt.willtopic` | float64 (all six) | `NaN` in inspected rows | `""` | `0.0` | Will topic absent in this capture; missing/fill distinction. |
| `mqtt.willtopic_len` | float64 (all six) | `NaN` in inspected rows | `""` | `0.0` | Will-topic length absent in this capture; missing/fill distinction. |

For numeric, Boolean, and empty examples, the raw string seen in the extracted
CSV is not necessarily the scalar passed to `FrozenCategoryEncoder`: an API
caller can parse it first. The current extractor itself does not perform that
conversion. Compatibility must be tested after any field-aware parsing against
the actual saved encoder, not inferred from visual similarity.

## Field semantics and extraction-method comparison

The MQTTset Kaggle dataset description identifies raw PCAP data and a separate
CSV feature folder, and says CSV features were extracted from PCAP using
TShark. The source column names (`frame.number`, `tcp.flags`,
`mqtt.conflags`, etc.) also align with TShark display-filter field names. The
current extractor uses those same field names. This is strong evidence that
the **field semantics** are intended to be the same, but the historical
TShark version and command are unavailable locally, so the exact formatting
and output-row selection cannot be reproduced from the source script here.

The local TShark 4.6.9 field registry reports:

- `tcp.flags`: `FT_UINT16`, hexadecimal base.
- `tcp.time_delta`: relative time, “Time since previous frame in this TCP
  stream.”
- `mqtt.conack.flags`, `mqtt.conflags`, and `mqtt.hdrflags`: unsigned
  8-bit values with hexadecimal display.
- MQTT flag leaves such as `mqtt.conflag.cleansess`, `mqtt.dupflag`, and
  `mqtt.retain`: Boolean fields.
- `mqtt.msg`: bytes.

The PCAP was decoded with `-d tcp.port==1884,mqtt` and TShark 4.6.9. Its
extracted rows preserve the TShark field values. Direct TShark inspection of
the first packets shows frames 1–3 are TCP setup/ack packets with no MQTT
message type; frame 4 is MQTT CONNECT and has `tcp.time_delta=0.001333200`.
The preceding stream packet is not an MQTT packet. This demonstrates that
`tcp.time_delta` is computed in the TCP-stream frame sequence, not by
subtracting the previous emitted MQTT-only row.

The original CSV sample similarly begins with TCP SYN/SYN-ACK/ACK rows and
has hundreds of missing MQTT message types among its first 500 rows. The
current extractor's `-Y mqtt` filter removes these records before output.
Because the original exporter configuration and PCAPs are absent, do not
assume which exact non-MQTT TCP frames were included in every source file;
the observed source rows prove that MQTT-only filtering is not equivalent to
the sampled original row set.

Packet-type-specific blanks are expected: e.g. `mqtt.conflag.*`,
`mqtt.kalive`, and `mqtt.protoname` are CONNECT fields; `mqtt.conack.*` belongs
to CONNACK; payload bytes belong to applicable data messages; subscription
fields require SUBSCRIBE/SUBACK. Training converted parsed empty cells into
nulls and then filled those nulls with 0. The PCAP extractor instead preserves
empty cells as empty strings. A blank caused by a field being absent must not
be confused with a literal `0`, an empty payload, or a parser column shift.

## Safe-normalization findings

### Demonstrated representation-only mappings

For each nonempty PCAP value in the following four features, I parsed the
hexadecimal string as an integer and compared it with the saved vocabulary's
hexadecimal strings. Every value had a matching saved category:

| Feature | Captured → matching saved representation |
|---|---|
| `tcp.flags` | `0x0018` → `0x00000018` |
| `mqtt.conack.flags` | `0x00` → `0x00000000` |
| `mqtt.conflags` | `0x02` → `0x00000002` |
| `mqtt.hdrflags` | `0x10` → `0x00000010`; `0x20` → `0x00000020`; `0x30` → `0x00000030`; `0xc0` → `0x000000c0`; `0xd0` → `0x000000d0`; `0xe0` → `0x000000e0` |

This confirms equal integer/byte values for the observed field strings and
that a padded representation exists in the exact model vocabulary. It does
not justify transforming arbitrary text: a future implementation should
strictly parse only valid field-specific hex, preserve missing values, map
only to an exact saved hex category, and reject malformed or unmatched
values. In particular, numeric category `0` is a training missing-value
sentinel and should not replace explicit hex zero.

TShark's Boolean field type and the source manifest's float dtypes support a
field-aware `False -> 0.0` and `True -> 1.0` conversion **for those Boolean
fields**. It is not a general string coercion rule. A converted value must
still be present in that feature's saved vocabulary; e.g., the saved
`mqtt.conack.flags.sp` and `mqtt.conflag.willflag` vocabularies contain only
zero, so true must remain rejected.

For integer-valued fields such as `tcp.len`, `mqtt.msgtype`, and
`mqtt.conack.val`, parsing decimal text to an integer preserves the value when
the text is a valid integer. Float-valued fields need parsing consistent with
the original pandas inference and an exact encoder membership check. For all
fields, empty cells should be treated as missing only when the feature is
absent, then filled according to the existing encoder. Do not equate empty
string with zero before confirming the field's semantics.

### Not demonstrated as safe

- **`tcp.time_delta`:** rounding the 21 capture values to six decimal places
  produces 20 distinct rounded values; only 18/21 rounded records land on a
  saved category. Rounding is lossy and does not resolve all rows. The captures
  are not paired, so the source's six-decimal examples do not prove a
  deterministic rounding rule.
- **`mqtt.msg`:** TShark defines this as bytes and represents the example
  payloads as hex. The captured values decode to
  `MQTTGuard test message` and `Temperature: 28`; neither exact hex string is
  in the saved vocabulary. Case normalization or byte decoding cannot turn
  different payload bytes into known training payloads.
- **Packet filtering:** changing `-Y mqtt` to include additional frames
  changes which rows the model sees. This is not a per-feature normalization
  and must be designed to match the original packet-selection methodology.

## Prioritized recommended corrections

1. **Reproduce the training row population first.** Determine from MQTTset raw
   PCAPs/source tooling which frames were exported and in what order. The
   observed source CSVs include TCP setup frames with no MQTT fields, whereas
   the current `-Y mqtt` default omits them. Do not guess a replacement filter;
   verify it against a representative original PCAP/CSV pair. The raw PCAPs
   are not in the current `data/Data/` checkout.
2. **Add a typed, field-aware representation stage after verifying row
   selection.** Use the saved training dtype metadata and field definitions:
   parse integer/float strings, parse actual TShark booleans only for Boolean
   features, preserve hex and payload bytes as strings, and represent absent
   fields as missing so the existing frozen encoder's `fillna(0)` applies.
   Never coerce malformed values silently, and verify every converted record
   with the actual `FrozenCategoryEncoder`.
3. **Canonicalize the four proven hexadecimal byte fields narrowly.** Pad or
   otherwise format only valid hex input to the exact saved category that has
   the same integer value. Add equivalence and rejection tests before changing
   extraction or API behavior.
4. **Investigate `tcp.time_delta` precision using a same-PCAP comparison.**
   Re-run the exact original PCAP with the known historical exporter/TShark
   configuration, then compare its raw timestamp and stream-delta fields
   against TShark 4.6.9. Do not round until a deterministic source rule is
   established and the transformation is shown to preserve intended meaning.
5. **Keep unknown payloads rejected under this model.** If the application
   must accept arbitrary MQTT payloads or unseen timing values, plan a new
   preprocessing/model version that handles continuous and high-cardinality
   features appropriately, with a held-out evaluation. Do not use fallback
   categories.
6. **Regenerate stale extraction metadata after validator changes.** The
   existing `mqttguard_test_features.json` records `is_compatible: true` and
   21 valid rows from before the validator fix. A fresh run using the corrected
   validator reports 0/21 compatible and 21/21 incompatible; the old JSON
   must not be used as current evidence.

## Tests and limitations

- Confirmed with local TShark 4.6.9 that the PCAP decodes on port 1884 and
  produces the 21-row MQTT-only feature CSV.
- Read representative examples from the first 500 rows of all six training
  CSVs and compared their full-source dtypes with the saved manifest.
- Confirmed all observed nonempty values in the four listed hexadecimal
  fields map to same-integer saved hex categories.
- Confirmed six-decimal rounding is insufficient for all `tcp.time_delta`
  rows and neither nonempty extracted payload is an exact saved category.
- Existing Python tests: `python -m pytest -q -p no:cacheprovider` —
  **55 passed**, with one existing Starlette/AnyIO deprecation warning.

Limitations: source CSVs and the current PCAP are different captures; original
PCAP files and the original TShark export command/version are absent locally.
Thus this comparison can establish the observed representations, row-selection
difference, known TShark field types, and saved-vocabulary membership, but
cannot attribute every timing/category difference to a specific historical
TShark release or exporter setting.

## References

- MQTTset dataset description and organization:
  <https://www.kaggle.com/datasets/cnrieiit/mqttset>
- Wireshark TCP display-filter reference:
  <https://www.wireshark.org/docs/dfref/t/tcp.html>
- Wireshark MQTT display-filter reference:
  <https://www.wireshark.org/docs/dfref/m/mqtt.html>
