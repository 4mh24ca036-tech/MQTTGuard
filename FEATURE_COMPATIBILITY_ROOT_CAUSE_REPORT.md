# MQTTGuard 33-Feature Compatibility Root-Cause Report

## Executive conclusion

Neither filter experiment produced a model-compatible record:

| Experiment | Filter | Records | Rows with MQTT message type | Rows without MQTT message type | Compatible | Incompatible |
|---|---|---:|---:|---:|---:|---:|
| A | `mqtt` | 21 | 21 | 0 | 0 | 21 |
| B | `tcp.port==1884` | 70 | 21 | 49 | 0 | 70 |

These are **strict raw-CSV comparisons** against the saved frozen vocabularies.
The extractor writes every field as text and preserves absent fields as the
empty string `""`. The validator's model-compatible behavior mirrors the
encoder's category lookup; it does not parse numbers, convert booleans, or
interpret `""` as null. Therefore, an “unseen occurrence” in the table below
means the exact cell value read from the extracted CSV had no exact category
match. It does **not** by itself prove a genuinely new semantic value.

The evidence supports four distinct causes:

1. **Representation/type mismatch:** numeric and Boolean values are emitted
   as text; strict exact-category checking rejects those strings even where
   the corresponding numeric or Boolean category may exist.
2. **Missing representation mismatch:** absent MQTT fields are CSV empty
   strings. Training reads them as null and later fills nulls with numeric
   zero; the extractor preserves `""`, so the saved encoder's `fillna(0)`
   does not replace them.
3. **Demonstrably equivalent hexadecimal formatting:** all observed nonempty
   TCP/MQTT flag values in these experiments have same-integer padded
   hexadecimal spellings in the saved vocabulary. This is strong evidence for
   these specific bytes being representationally different, not numerically
   unseen.
4. **Likely genuine unseen data / extraction-context differences:** the
   capture's `tcp.time_delta` values do not exactly match the saved float
   categories, and its two nonempty `mqtt.msg` payloads do not match any saved
   payload category. These need further controlled evidence; do not round,
   substitute, or fall back.

Test B retained the 49 TCP packets without MQTT dissection but did not make
records compatible. It introduced more TCP flag and timing values and more
packet-type-specific empty MQTT fields. It is not evidence that Test B
reproduces MQTTset extraction.

## Evidence scope and limits

Read-only evidence used:

- `MODEL_FEATURE_COMPATIBILITY_REPORT.md`
- `FEATURE_REPRESENTATION_COMPARISON.md`
- `results/filter_compatibility_20261108/test_a_validation.json`
- `results/filter_compatibility_20261108/test_b_validation.json`
- `results/filter_compatibility_20261108/comparison_summary.json`
- The saved `features.json`, `preprocessing.joblib`, `preprocessing.py`, and
  `frozen_pipeline.joblib` under
  `models/rf_baseline_seed7/20261015_151127/`.
- The existing representative source-row comparison of the six MQTTset CSVs.

The training pipeline reads the 33 fields with `low_memory=False`, fills
actual nulls with numeric zero, casts them to categories, and freezes those
vocabularies. The inference encoder uses exact `pd.Categorical` membership
after `fillna(0)`; it does not perform field-specific parsing. The saved
`preprocessing.joblib` dictionary vocabularies were previously checked to
match all 33 categories in the inference pipeline.

The MQTTset source files are from different captures. Their first 500-row
samples include TCP handshake records without `mqtt.msgtype`; the current
Test A filter emits only MQTT-decoded records, while Test B captures all
port-1884 TCP packets in this one PCAP. The original MQTTset PCAPs, exporter
script, TShark version, exact extraction command, and output settings are not
available here. Consequently, this comparison cannot establish a
packet-for-packet match or identify the exact historical cause of timing and
payload differences.

## How to read the ranked feature table

- **Vocabulary examples** are representative examples from the saved model's
  category lists, not a complete list.
- **A/B raw examples** are the raw strings found in the filter experiment CSVs.
- `empty A/B` counts exact empty cells (`""`) for that feature.
- `unseen A/B` is **distinct exact raw values / occurrences** rejected by the
  saved category membership check. Empty strings count as values here. The
  examples show the observed exact values when useful.
- Every one of the 33 features has at least one raw unseen occurrence in both
  experiments; this is expected because values are compared as strings
  without parsing and because some fields are empty.
- Rank prioritizes likely semantic blockers after distinguishing
  representation from values that may be genuinely unsupported. It is not a
  measure of model importance.
- Confidence refers to the stated diagnosis, not to any prediction outcome.

## Ranked per-feature root-cause table

| Rank | Feature | Saved vocabulary examples (category count) | A: raw examples; empty; unseen distinct / occurrences | B: raw examples; empty; unseen distinct / occurrences | Mismatch type and likely explanation | Confidence | Further investigation required |
|---:|---|---|---|---|---|---|---|
| 1 | `tcp.time_delta` | `-2e-06`, `0.0`, `1e-06` (23,393) | `0.000000000`, `0.001333200`, `0.000931300`; 0; 21 / 21 | `0.000000000`, `0.000005700`, `0.000005900`; 0; 64 / 70 | High-cardinality numeric time values are strings in CSV; after type-aware parsing, prior comparison still found unseen timing values. Same field semantics are likely, but capture timing, precision, and stream context differ. | High that raw strings are rejected; medium-high that many typed values are genuinely outside this vocabulary. | Compare the same packets with the original MQTTset exporter/version and timestamp precision. Do not round or map to nearest category. |
| 2 | `mqtt.msg` | `0`, `24746f706963`, `2d31` (49,962) | `""`, `4d51545447756172642074657374206d657373616765`, `54656d70657261747572653a203238`; 14; 3 / 21 | Same values; 63; 3 / 70 | Empty cells are representation of absence; two payload byte strings are present. Prior exact comparison showed neither nonempty payload is a saved category. This is a genuine payload/category mismatch, not just hex padding. | High for exact values absent; medium for broader cause because captures differ. | Obtain paired MQTTset PCAP/CSV data; compare payload bytes and field occurrence rules. If arbitrary payloads must be supported, this is a future preprocessing/model-design issue. |
| 3 | `tcp.flags` | `0x00000002`, `0x00000004`, `0x00000010` (8) | `0x0018`; 0; 1 / 21 | `0x0002`, `0x0010`, `0x0011`, `0x0012`, `0x0018`; 0; 5 / 70 | Hex width differs. Every observed value parsed as an integer has a same-integer saved hex string, including `0x0018` → `0x00000018`; this is proven for the values observed. | High for equivalent-byte representation; high for strict string rejection. | Verify safe field-specific canonicalization tests against vocabulary and valid hex constraints before any implementation. |
| 4 | `mqtt.hdrflags` | `0`, `0x00000010`, `0x00000020` (14) | `0x10`, `0x20`, `0x30`, `0xc0`, `0xd0`, `0xe0`; 0; 6 / 21 | Same plus `""`; 49; 7 / 70 | TShark emits an 8-bit hex value while saved text is zero-padded. Every nonempty captured value has a same-integer saved category. Test B's empty rows are TCP frames without MQTT dissection. | High for tested values' byte equivalence and exact saved counterpart. | Confirm target formatting from source exporter; test canonicalizer on valid and malformed hex only. |
| 5 | `mqtt.conflags` | `0`, `0x00000002`, `0x00000082` (4) | `0x02`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | CONNECT flags byte is emitted with shorter hex spelling; `0x02` maps to saved `0x00000002`. Blank denotes packets without CONNECT flags, not necessarily a zero-valued flag. | High for observed byte equivalence. | Confirm absent-field selection and historical exporter formatting using a paired source capture. |
| 6 | `mqtt.conack.flags` | `0`, `0x00000000` (2) | `0x00`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | CONNACK byte `0x00` is numerically equivalent to saved padded hex. Empty means no CONNACK field. Distinguish explicit zero from absence. | High for byte equivalence; high that blank is absence for non-CONNACK packets. | Paired packet/export check; do not map blanks to hex zero as a formatting operation. |
| 7 | `mqtt.conack.flags.reserved` | `0.0` (1) | `False`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text vs numeric float category, plus absence outside CONNACK. `False` corresponds to zero at the Boolean-value level, but saved vocabulary has no true value. | High for TShark field type; medium-high for training's numeric representation mapping. | Confirm exact source rows/types and verify presence/absence semantics. |
| 8 | `mqtt.conack.flags.sp` | `0.0` (1) | `False`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Session Present Boolean is emitted as text; the only saved category is zero. Empty is field absent; true should not be mapped to zero. | High. | Paired source comparison; ensure actual true values remain rejected by this frozen vocabulary. |
| 9 | `mqtt.conack.val` | `0.0`, `5.0` (2) | `"0"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Decimal numeric string versus float category; blank is absent outside CONNACK. The numeric value `0`/`5` itself is in the vocabulary. | High for likely type-only mismatch on values; high for absence distinction. | Compare inferred source scalar dtype and exact encoder membership after a future parser proposal. |
| 10 | `mqtt.conflag.cleansess` | `0.0`, `1.0` (2) | `"True"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | TShark Boolean text versus float category; field applies to CONNECT. True/false has a direct Boolean interpretation, but current encoder does not coerce it. | High for field type; medium-high for one-to-one encoding. | Confirm original export writes numeric 0/1 and check paired CONNECT rows. |
| 11 | `mqtt.conflag.passwd` | `0.0`, `1.0` (2) | `"False"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text versus numeric float, and CONNECT-only field absence. | High for type mismatch; medium-high for numeric mapping. | Compare source CONNECT rows and validate both boolean states against vocabulary. |
| 12 | `mqtt.conflag.qos` | `0.0` (1) | `"0"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Numeric text and CONNECT-specific absence; saved vocabulary contains only `0.0`. | High. | Paired CONNECT data; verify whether any nonzero QoS occurs and is unsupported. |
| 13 | `mqtt.conflag.reserved` | `0.0` (1) | `"False"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text versus numeric zero; the saved vocabulary contains only zero. | High. | Verify original exporter representation and preserve rejection for true. |
| 14 | `mqtt.conflag.retain` | `0.0` (1) | `"False"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text versus numeric zero, with CONNECT-only absence. Vocabulary contains only zero. | High. | Compare field values in a paired CONNECT row; verify true remains out-of-vocabulary. |
| 15 | `mqtt.conflag.uname` | `0.0`, `1.0` (2) | `"False"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text versus float category, and field absence outside CONNECT. | High for type mismatch; medium-high for mapping. | Compare paired source values and test both Boolean states. |
| 16 | `mqtt.conflag.willflag` | `0.0` (1) | `"False"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Boolean text versus numeric zero; vocabulary only contains zero, despite field semantics permitting true. | High. | Test a source CONNECT with will flag true; do not substitute a known category. |
| 17 | `mqtt.dupflag` | `0.0`, `1.0` (2) | `"False"`, `""`; 14; 2 / 21 | Same; 63; 2 / 70 | Boolean string vs numeric float; absent for packet types without DUP flag. | High for type mismatch; medium-high for mapping. | Confirm raw TShark Boolean output and field occurrence on packet type. |
| 18 | `mqtt.retain` | `0.0`, `1.0` (2) | `"False"`, `""`; 14; 2 / 21 | Same; 63; 2 / 70 | Boolean text vs numeric float; missing on packet types without retain bit. | High for field type; medium-high for mapping. | Verify true/false states against corresponding source packet rows. |
| 19 | `mqtt.kalive` | `0.0`, `1.0`, `2.0` (7) | `"60"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Decimal string vs numeric float; field is present on CONNECT only. The inferred typed value was previously found in the saved categories. | High for strict representation mismatch. | Compare exact scalar parsing and source export; no semantic value issue established for 60. |
| 20 | `mqtt.len` | `0.0`, `2.0`, `3.0` (93) | `"0"`, `"12"`, `"2"`, `"33"`, `"38"`; 0; 5 / 21 | Same plus `""`; 49; 6 / 70 | Numeric strings vs float categories; B's TCP-only rows have no MQTT remaining-length field. Prior inferred-type check found observed numeric values in vocabulary. | High for type mismatch; high for TCP-only missingness in B. | Compare typed source/export values only after a defined parser proposal; verify field presence by packet type. |
| 21 | `mqtt.msgid` | `0.0`, `1.0`, `2.0` (9,999) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | Every selected row has an empty message ID. This is packet/QoS dependent absence, not evidence of a novel identifier. Empty string does not equal training's numeric fill value. | High for observed absence; medium for expected behavior across all packet types. | Check message types and QoS-specific requirements; compare original export's fill result. |
| 22 | `mqtt.msgtype` | `0.0`, `1.0`, `2.0` (11) | `"1"`, `"2"`, `"3"`, `"12"`, `"13"`, `"14"`; 0; 6 / 21 | Same plus `""`; 49; 7 / 70 | MQTT type numbers are decimal strings, likely representable as saved numeric categories. B's 49 no-type rows are TCP packets without MQTT dissection. | High for B distinction; high for strict string issue. | Confirm source writer's type inference and how original non-MQTT rows were represented/selected. |
| 23 | `mqtt.proto_len` | `0.0`, `4.0` (2) | `"4"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Numeric string vs float plus CONNECT-only absence. | High. | Compare parsed source value and field presence in paired CONNECT traffic. |
| 24 | `mqtt.protoname` | `0`, `MQTT` (2) | `MQTT`, `""`; 17; 1 / 17 | Same; 66; 1 / 66 | Literal `"MQTT"` matches the saved category. The only raw unseen is empty string on non-CONNECT rows; this is missing representation, not an unseen protocol name. | High. | Confirm source null-to-zero path and avoid conflating empty with literal string. |
| 25 | `mqtt.qos` | `0.0`, `1.0` (2) | `"0"`, `""`; 14; 2 / 21 | Same; 63; 2 / 70 | Numeric string vs float plus packet-specific absence. Inferred values were seen in the saved vocabulary. | High. | Check exact parsed categories for all present capture values and packet types. |
| 26 | `mqtt.sub.qos` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No SUBSCRIBE feature value occurs in the capture; all empty. It is missingness, not a distinct unseen QoS value. | High for capture. | Include a controlled SUBSCRIBE packet and compare with training's representation. |
| 27 | `mqtt.suback.qos` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No SUBACK feature value occurs in the capture; all empty. | High for capture. | Include a controlled SUBACK packet; verify how source CSV handles absence. |
| 28 | `mqtt.ver` | `0.0`, `4.0` (2) | `"4"`, `""`; 17; 2 / 21 | Same; 66; 2 / 70 | Version value as numeric text plus CONNECT-only absence. `4` is in the saved vocabulary as numeric. | High. | Compare the actual parsed source scalar and TShark field version semantics. |
| 29 | `mqtt.willmsg` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No Will Message in this traffic. The empty string is missing field data, not a known payload or numeric zero. | High for observed capture; medium for expected field semantics. | Capture CONNECT with a will and compare with a source row containing a will. |
| 30 | `mqtt.willmsg_len` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No Will Message length is present. Empty is missing; numeric zero is the training fill category. | High for observed capture. | Same paired Will CONNECT test; verify absent vs present-empty distinction. |
| 31 | `mqtt.willtopic` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No Will Topic is present; empty does not establish a literal empty topic. | High for observed capture. | Compare a Will CONNECT and source export. |
| 32 | `mqtt.willtopic_len` | `0.0` (1) | `""`; 21; 1 / 21 | Same; 70; 1 / 70 | No Will Topic length is present; missing vs numeric fill sentinel. | High for observed capture. | Compare a Will CONNECT and source export. |
| 33 | `tcp.len` | `0`, `1`, `2` (773) | `"14"`, `"2"`, `"35"`, `"4"`, `"40"`; 0; 5 / 21 | Same plus `"0"`; 0; 6 / 70 | Raw decimal strings are rejected by exact comparison; previous type-inferred comparison found all observed numeric values in the saved vocabulary. B adds TCP handshake length 0, which exists as an integer training category. | High for strict type mismatch; high for integer membership after parsing. | Verify parser dtype and same-packet values against source export; do not infer that the full extraction pipeline matches. |

## Largest compatibility blockers

### 1. Strict raw output representation rejects the entire row

The extractor CSV preserves all 33 columns as strings. For numeric fields such
as `tcp.len` (`"14"` vs saved integer `14`) and Boolean fields such as
`mqtt.dupflag` (`"False"` vs saved float `0.0`), the raw exact-category check
cannot succeed. Empty strings likewise remain strings and do not receive the
training/inference null fill. Thus the raw validator's 0/21 and 0/70
compatibility totals are correct for the exact data passed to it, but should
not be interpreted as 33 independent semantic data errors per row.

### 2. Timing categories

`tcp.time_delta` has 23,393 exact floating categories and is the strongest
likely genuine blocker after scalar parsing. Test A has 21 unique string
values; Test B has 64 unique values across 70 rows. The earlier type-inferred
comparison also found unseen times. The source values and capture values are
from different traces, so this does not prove a computation mismatch, but it
does show the current exact-category design is fragile for new TCP streams.
Test B adds very small setup-packet deltas and does not improve the match.

### 3. Payload categories

`mqtt.msg` has 49,962 saved categories, but both nonempty payloads in the
capture are unseen exactly. Because this feature is TShark bytes rendered as
hex, the payloads are content, not merely differently padded numeric flags.
This is a genuine vocabulary miss for these observed payload strings. It may
be intrinsic to using high-cardinality payload bytes as exact categories.

### 4. Packet-specific missingness and packet population

Test A has missing MQTT fields on every row; Test B has missing MQTT fields on
every row, and 49 rows have no `mqtt.msgtype`. Fields such as `mqtt.conflags`,
`mqtt.conack.flags`, `mqtt.msg`, `mqtt.msgid`, subscription QoS, and will
fields are naturally absent for many packet types. Source training replaced
actual nulls with numeric zero; extracted CSV empties remain `""`. Test B
retains the TCP handshake packets, but all packet-specific empties are still
raw empty strings. The source CSV samples also contain non-MQTT TCP frames,
but their exact selection criteria and full extraction command are unknown.

### 5. Flag text width

TCP flags and MQTT flags are low-cost, well-evidenced representation
discrepancies for the captured values. Numeric parsing demonstrates that the
observed values map to exact saved hexadecimal strings with identical integer
values. They contribute strict raw rejection but are not the most likely
fundamental blocker once safely parsed.

## What is established vs. unresolved

**Established from local artifacts and the experiment:**

- Both CSVs have the exact 33 feature columns/order.
- The frozen model vocabulary is the actual inference vocabulary.
- A raw empty field is not a pandas missing value under the extractor's
  parser, and exact category validation rejects it.
- Test B has 70 records: 21 MQTT-dissected rows and 49 without MQTT
  dissection; Test A has the 21 MQTT-dissected rows.
- Exact raw comparison rejects every row in both experiments.
- For the specific observed nonempty `tcp.flags`, `mqtt.conack.flags`,
  `mqtt.conflags`, and `mqtt.hdrflags` values, integer parsing finds matching
  padded hex vocabulary values.
- The `mqtt.msg` payload strings are not exact saved categories; timing values
  also fail exact category checks.

**Not established:**

- That Test B matches the original MQTTset packet filter or row population.
- That every numeric/Boolean string becomes compatible after a particular
  parser; the current experiment explicitly did not transform values.
- That timing deltas differ because of TShark version rather than different
  captures, stream history, capture points, timestamp resolution, or packet
  ordering.
- That payload values are encoded differently rather than genuinely different
  messages. Their displayed form is hex bytes, but no matching packet exists
  across the independent captures.
- That these compatibility failures imply any specific classification
  accuracy or attack-detection behavior.

## Highest-value next controlled experiment

Obtain one original MQTTset PCAP and its corresponding original CSV rows from
the same capture. Select a small sequence containing a TCP handshake,
CONNECT, CONNACK, PUBLISH, and at least one packet type with a normally absent
field. Then:

1. Run the original supplied export command/toolchain if available and record
   exact TShark version, decode settings, filter, field options, packet
   ordering, and timestamp precision.
2. Run current TShark 4.6.9 on that **same PCAP**, first with the original
   filter/settings and then with both experiment filters.
3. Align rows by frame number or packet identity; compare raw values, pandas
   inferred scalar types, absent-field representations, and `tcp.time_delta`
   for the same packets.
4. Compare the aligned, unmodified records against the saved encoder and
   report per-feature category membership. Do not change values during this
   comparison.

This same-PCAP comparison is the best way to separate exporter/version/row
selection differences from ordinary capture-to-capture novelty. If it is
unavailable, the next-best experiment is a new controlled MQTTGuard capture
that includes the MQTTset-like TCP handshake and each relevant packet type;
it can test current field semantics but cannot reproduce the original
exporter.

## Test result

The requested test command was attempted:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

It could not run in this session because the command runner could not start
PowerShell (`pwsh.exe` and `powershell.exe` were unavailable). No current-run
test result can therefore be claimed. The last previously recorded suite
result in the project history was **55 passed, 1 warning** (Starlette/AnyIO
deprecation warning); that is historical evidence, not a result of this
report-writing session.

No Python source files, datasets, model artifacts, category vocabularies,
extractor defaults, or existing reports were modified. No values were
normalized or transformed.
