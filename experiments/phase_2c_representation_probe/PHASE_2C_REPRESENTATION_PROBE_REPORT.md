# Phase 2C Isolated Representation Probe

## Scope

This experiment applies only evidence-supported representation conversions in this folder. It does not call the prediction API, make predictions, mutate the saved model, or alter the production pipeline. Empty cells and MQTT payload values are preserved. Unknown values are never mapped to fallback categories. `tcp.time_delta` is parsed as float64 without rounding.

Inputs:

- `test_a`: `C:\MQTTGuard\results\filter_compatibility_20261108\test_a_mqtt_only.csv`
- `test_b`: `C:\MQTTGuard\results\filter_compatibility_20261108\test_b_tcp_port.csv`
- `features_json`: `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\features.json`
- `dataset_manifest`: `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\dataset_manifest.json`
- `preprocessing_categories`: `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\preprocessing.joblib`
- `frozen_pipeline`: `C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\frozen_pipeline.joblib`

The saved category lists were checked against the preprocessing step in `frozen_pipeline.joblib`; all expected feature names/order came from `features.json`.

## Compatibility by conversion stage

The hexadecimal, numeric, and Boolean rows each apply only that conversion family to the original values. The final row applies all three together.

| Test | Records | Original compatible | After hex | After numeric | After Boolean | All conversions | Still incompatible |
|---|---:|---:|---:|---:|---:|---:|---:|
| Test A | 21 | 0 | 0 | 0 | 0 | 0 | 21 |
| Test B | 70 | 0 | 0 | 0 | 0 | 0 | 70 |

## Feature membership after all supported conversions

The `unmatched distinct / occurrences` column lists exact input values not accepted by the saved encoder after all conversions. Empty values count as unmatched and remain empty.

| Test | Feature | Matched occurrences | Unmatched distinct / occurrences | Unmatched values |
|---|---|---:|---:|---|
| A | `tcp.flags` | 21 | 0 / 0 | — |
| A | `tcp.time_delta` | 4 | 17 / 17 | `0.0001325` (1), `0.0001768` (1), `0.0002171` (1), `0.0002574` (1), `0.0003027` (1), `0.0007478` (1) |
| A | `tcp.len` | 21 | 0 / 0 | — |
| A | `mqtt.conack.flags` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conack.flags.reserved` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conack.flags.sp` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conack.val` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.cleansess` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.passwd` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.qos` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.reserved` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.retain` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.uname` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflag.willflag` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.conflags` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.dupflag` | 7 | 1 / 14 | `` (14) |
| A | `mqtt.hdrflags` | 21 | 0 / 0 | — |
| A | `mqtt.kalive` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.len` | 21 | 0 / 0 | — |
| A | `mqtt.msg` | 0 | 3 / 21 | `` (14), `4d51545447756172642074657374206d657373616765` (6), `54656d70657261747572653a203238` (1) |
| A | `mqtt.msgid` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.msgtype` | 21 | 0 / 0 | — |
| A | `mqtt.proto_len` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.protoname` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.qos` | 7 | 1 / 14 | `` (14) |
| A | `mqtt.retain` | 7 | 1 / 14 | `` (14) |
| A | `mqtt.sub.qos` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.suback.qos` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.ver` | 4 | 1 / 17 | `` (17) |
| A | `mqtt.willmsg` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.willmsg_len` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.willtopic` | 0 | 1 / 21 | `` (21) |
| A | `mqtt.willtopic_len` | 0 | 1 / 21 | `` (21) |
| B | `tcp.flags` | 70 | 0 / 0 | — |
| B | `tcp.time_delta` | 12 | 56 / 58 | `0.0001024` (1), `0.0001325` (1), `0.0001768` (1), `0.0002171` (1), `0.0002275` (1), `0.0002574` (1) |
| B | `tcp.len` | 70 | 0 / 0 | — |
| B | `mqtt.conack.flags` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conack.flags.reserved` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conack.flags.sp` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conack.val` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.cleansess` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.passwd` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.qos` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.reserved` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.retain` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.uname` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflag.willflag` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.conflags` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.dupflag` | 7 | 1 / 63 | `` (63) |
| B | `mqtt.hdrflags` | 21 | 1 / 49 | `` (49) |
| B | `mqtt.kalive` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.len` | 21 | 1 / 49 | `` (49) |
| B | `mqtt.msg` | 0 | 3 / 70 | `` (63), `4d51545447756172642074657374206d657373616765` (6), `54656d70657261747572653a203238` (1) |
| B | `mqtt.msgid` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.msgtype` | 21 | 1 / 49 | `` (49) |
| B | `mqtt.proto_len` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.protoname` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.qos` | 7 | 1 / 63 | `` (63) |
| B | `mqtt.retain` | 7 | 1 / 63 | `` (63) |
| B | `mqtt.sub.qos` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.suback.qos` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.ver` | 4 | 1 / 66 | `` (66) |
| B | `mqtt.willmsg` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.willmsg_len` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.willtopic` | 0 | 1 / 70 | `` (70) |
| B | `mqtt.willtopic_len` | 0 | 1 / 70 | `` (70) |

## Conversion evidence and unresolved features

| Test | Conversion outcomes | `tcp.time_delta` after exact numeric parse | `mqtt.msg` |
|---|---|---|---|
| A | converted 207; preserved empty 402; rejected 0; unmatched feature-value occurrences after conversion 499 | 4 / 21 exact category matches; 17 unmatched (no rounding) | 2 distinct nonempty; unseen: `4d51545447756172642074657374206d657373616765`, `54656d70657261747572653a203238` |
| B | converted 354; preserved empty 1676; rejected 0; unmatched feature-value occurrences after conversion 2010 | 12 / 70 exact category matches; 58 unmatched (no rounding) | 2 distinct nonempty; unseen: `4d51545447756172642074657374206d657373616765`, `54656d70657261747572653a203238` |

## Missing MQTT fields by packet type

The table reports exact empty strings from the original CSV and groups them by raw `mqtt.msgtype`; blank `mqtt.msgtype` means no decoded message type in the extraction output. No empty values were filled.

| Test | Packet type counts | Fields with absence counts by packet type |
|---|---|---|
| A | `{"1": 4, "12": 1, "13": 1, "14": 4, "2": 4, "3": 7}` | `mqtt.conack.flags` (1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.flags.reserved` (1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.flags.sp` (1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.val` (1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conflag.cleansess` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.passwd` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.qos` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.reserved` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.retain` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.uname` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.willflag` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflags` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.dupflag` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.kalive` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.msg` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.msgid` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.proto_len` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.protoname` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.qos` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.retain` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.sub.qos` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.suback.qos` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.ver` (12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willmsg` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willmsg_len` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willtopic` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willtopic_len` (1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7) |
| B | `{"": 49, "1": 4, "12": 1, "13": 1, "14": 4, "2": 4, "3": 7}` | `mqtt.conack.flags` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.flags.reserved` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.flags.sp` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conack.val` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 3: 7); `mqtt.conflag.cleansess` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.passwd` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.qos` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.reserved` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.retain` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.uname` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflag.willflag` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.conflags` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.dupflag` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.hdrflags` (: 49); `mqtt.kalive` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.len` (: 49); `mqtt.msg` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.msgid` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.msgtype` (: 49); `mqtt.proto_len` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.protoname` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.qos` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.retain` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4); `mqtt.sub.qos` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.suback.qos` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.ver` (: 49, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willmsg` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willmsg_len` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willtopic` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7); `mqtt.willtopic_len` (: 49, 1: 4, 12: 1, 13: 1, 14: 4, 2: 4, 3: 7) |

## Incompatibility reasons

A record is compatible only when all 33 feature values are exact members of their corresponding frozen category lists. Each stage stores the incompatible zero-based row indices and every unmatched feature in `representation_probe_summary.json`. Unmatched values are not automatically replaced.

The staged CSVs contain the final combined conversion output only. They preserve empty strings and payload bytes-as-hex text, and leave malformed/unseen inputs unchanged.

## Conclusion

This probe only establishes whether the specified representation conversions improve encoder compatibility for these two captures. It does not establish prediction quality or attack detection. A separate experimental prediction test is justified only if at least one record becomes fully compatible; otherwise prediction would remain blocked by exact category rejection. A compatible record would still require explicit review of the experimental conversion rules before any model prediction.

## Verification

- The six source CSV SHA-256 values match the hashes recorded in the saved
  training dataset manifest.
- The probe writes only its two transformed CSVs, JSON summary, and report
  under this experiment directory. It does not write to model/data/source
  report locations, the extractor, or the API.
- No retraining or prediction API call occurred.
- Full suite command:

  ```powershell
  & .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
  ```

- Result: **62 passed, 1 Starlette/AnyIO deprecation warning in 7.61
  seconds**. Pytest also printed an ignored temp-directory cleanup
  `PermissionError` after the passing result.
