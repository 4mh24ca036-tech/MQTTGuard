# MQTTGuard Model Feature Compatibility Report

## Executive summary

The 21-record PCAP is **not compatible with the saved model as currently
represented**. The previous API attempt returned HTTP 422 for all 21 records,
and the corrected `FeatureValidator` now also rejects all 21 when given the
same strict string-valued CSV representation used by `extract_pcap.py`.

The false compatibility result came from loading `preprocessing.joblib` as
though it were a transformer. It is actually a dictionary whose `categories`
entry contains the model vocabularies. The authoritative inference transformer
is `frozen_pipeline.joblib`'s `preprocess` step. I compared the category arrays
in both artifacts: all 33 feature vocabularies match exactly.

No normalization, value substitution, feature-contract change, retraining, or
model-artifact modification was made. This 21-record legitimate-traffic capture
does not establish attack-detection performance.

## Evidence and methodology

- Training and class-source order were read from
  `models/rf_baseline_seed7/20261015_151127/train_rf.py` and
  `preprocessing.py`. The six sources are `legitimate_1w.csv` (legitimate),
  `slowite.csv` (slowite), `malaria.csv` (DoS), `malformed.csv` (malformed),
  `flood.csv` (flood), and `bruteforce.csv` (bruteforce).
- The training script reads the 33 named features with `low_memory=False`,
  fills nulls with numeric zero, casts columns to pandas categories, and builds
  global categories before splitting. It does not stringify all features,
  normalize hexadecimal text, or scale numeric fields.
- `dataset_manifest.json` records per-source pre-category dtypes and hashes.
  These dtypes and the saved vocabularies were used below; the large original
  source CSVs were not reread in full.
- `preprocessing.joblib` is a dictionary with `categories`, `features`,
  `classes`, `seed`, and `missing_fill_value`. Its 33 category arrays exactly
  equal `frozen_pipeline.joblib`'s `named_steps["preprocess"].categories`.
- The extracted CSV was evaluated in two forms: (1) pandas type inference,
  then JSON record conversion, matching the prior prediction request path; and
  (2) `extract_pcap.py`'s strict CSV read (`dtype=str`, empty cells preserved).
  Each value was checked with the saved category list using the same
  `fillna(0)` and `pd.Categorical(..., categories=...).codes` behavior as the
  saved `FrozenCategoryEncoder`.
- The strict string representation has type mismatches across most fields:
  the model receives JSON scalar types, and the encoder does not coerce numeric
  strings or empty strings to numbers/nulls. This is why the strict-CSV counts
  can be higher than the inferred-JSON counts. The validator now reports
  compatibility for the actual DataFrame values it is given; it does not
  silently guess a conversion.

## Per-feature comparison

“Training dtype(s)” are the dtypes recorded before categorical conversion in
the source manifest. “Inferred unseen” is unique unseen values / affected rows
after reading the PCAP CSV with pandas type inference and converting rows to
the API-style JSON representation. “Strict-string unseen” is the affected-row
count when read exactly as the extraction CLI reads it (all 21 rows per
feature, except `mqtt.protoname`, where 17 rows are unseen).

| Feature | Training dtype(s) | Saved categories | Inferred dtype / distinct | Inferred unseen (unique / rows; examples) | Strict-string unseen rows |
|---|---|---:|---|---|---:|
| `tcp.flags` | object | 8 | object / 1 | 1 / 21: `0x0018` | 21 |
| `tcp.time_delta` | float64 | 23,393 | float64 / 21 | 17 / 17: `0.0013332`, `0.0009313`, `0.0001325` | 21 |
| `tcp.len` | int64 | 773 | int64 / 5 | 0 / 0 | 21 |
| `mqtt.conack.flags` | object | 2 | object / 2 | 1 / 4: `0x00` | 21 |
| `mqtt.conack.flags.reserved` | float64 | 1 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conack.flags.sp` | float64 | 1 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conack.val` | float64 | 2 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.conflag.cleansess` | float64 | 2 | object / 2 | 1 / 4: `True` | 21 |
| `mqtt.conflag.passwd` | float64 | 2 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conflag.qos` | float64 | 1 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.conflag.reserved` | float64 | 1 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conflag.retain` | float64 | 1 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conflag.uname` | float64 | 2 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conflag.willflag` | float64 | 1 | object / 2 | 1 / 4: `False` | 21 |
| `mqtt.conflags` | object | 4 | object / 2 | 1 / 4: `0x02` | 21 |
| `mqtt.dupflag` | float64 | 2 | object / 2 | 1 / 7: `False` | 21 |
| `mqtt.hdrflags` | object | 14 | object / 6 | 6 / 21: `0x10`, `0x20`, `0x30` | 21 |
| `mqtt.kalive` | float64 | 7 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.len` | float64 | 93 | int64 / 5 | 0 / 0 | 21 |
| `mqtt.msg` | float64, object | 49,962 | object / 3 | 2 / 7: `4d51545447756172642074657374206d657373616765`, `54656d70657261747572653a203238` | 21 |
| `mqtt.msgid` | float64 | 9,999 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.msgtype` | float64 | 11 | int64 / 6 | 0 / 0 | 21 |
| `mqtt.proto_len` | float64 | 2 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.protoname` | object | 2 | object / 2 | 0 / 0 | 17 |
| `mqtt.qos` | float64 | 2 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.retain` | float64 | 2 | object / 2 | 1 / 7: `False` | 21 |
| `mqtt.sub.qos` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.suback.qos` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.ver` | float64 | 2 | float64 / 2 | 0 / 0 | 21 |
| `mqtt.willmsg` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.willmsg_len` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.willtopic` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |
| `mqtt.willtopic_len` | float64 | 1 | float64 / 1 | 0 / 0 | 21 |

The strict-string row counts do **not** mean all 21 records have 33 distinct
unknown semantic values. They show that reading the CSV as text turns numeric
values into strings and preserves blank cells as `""`; both differ from the
training representation. `fillna(0)` handles nulls but does not convert an
empty string or numeric string into the training value.

## Root-cause analysis

### Validator artifact loading

`src/feature_validator.py` previously expected `preprocessing.joblib` to expose
a `.categories` attribute or `.steps`. Since it is a dictionary, category
loading silently left `categories=None`, and category checks were skipped.
Consequently, 21 incompatible rows were reported as compatible. The validator
now reads the artifact's `categories` mapping, checks that it includes all 33
features, and reports a failed compatibility check if requested model
vocabularies cannot be loaded.

The category check now runs the same category-code operation as
`FrozenCategoryEncoder`, including categorical-to-object conversion and
`fillna(0)`. It records the distinct unseen values and counts each rejected
record once. Missing vocabulary errors are surfaced instead of being treated
as success.

### Six reported features

- **`tcp.flags`**: Training categories include zero-padded strings such as
  `0x00000018`; TShark emitted `0x0018`. Parsing both as hexadecimal yields the
  same integer (`0x18`), so this is a plausible formatting-only difference.
  The saved encoder still compares the strings exactly, and no normalization
  has been applied.
- **`tcp.time_delta`**: Training saved 23,393 exact floating-point categories,
  with examples at microsecond precision (`-2e-06`, `0.0`, `1e-06`). The
  capture contains 17 distinct unseen timing values at higher precision.
  These are not merely display padding; rounding or replacing them with nearby
  categories would alter values and could change predictions.
- **`mqtt.conack.flags`**: The emitted `0x00` differs textually from the saved
  `0x00000000` vocabulary (which coexists with numeric sentinel `0`). It is a
  candidate for a width-format comparison, but remains unseen by the encoder.
- **`mqtt.conflags`**: TShark emitted `0x02`; the model has four categories
  including padded hexadecimal strings and numeric sentinel `0`. The shorter
  representation is not in the vocabulary.
- **`mqtt.hdrflags`**: The capture has six distinct values, including short
  forms such as `0x10`, `0x20`, and `0x30`; all six are unseen in the
  inferred-JSON comparison. This field is encoded as a category, not decoded
  into independent flag bits.
- **`mqtt.msg`**: The training vocabulary has 49,962 categories. The capture
  introduced two distinct payload hex strings, affecting seven rows. Payload
  contents are variable; an unknown payload is genuinely new input, not a
  formatting variant established to be equivalent.

Several additional flag fields are emitted as textual `False`/`True` while
training records numeric `0.0`/`1.0`. These values may describe the same
boolean state, but the current model uses exact category membership, so they
are rejected. This is a type/representation mismatch, not evidence that the
encoder treats arbitrary strings as booleans.

### Prediction outcome

The previous API test submitted 21 records and received 21 HTTP 422 responses.
The exact saved encoder rejects all 21 when given those inferred-JSON records;
the strict-string form used by the extraction CLI likewise has zero fully
compatible records. No class prediction was produced. Category validation
success or a passing schema check alone is not evidence that prediction will
succeed.

## Recommendations

| Option | Benefits | Tradeoffs | Preserve current model? |
|---|---|---|---|
| **A. Safe representation normalization** | Can resolve proven format-only discrepancies such as equivalent hexadecimal width or boolean text versus numeric values. | Must be justified field-by-field against protocol semantics, the saved category vocabulary, and real training examples. Incorrect conversion changes model inputs. Does not solve unseen timing values or payloads. | Yes, if each normalization maps only to an exactly equivalent saved value and is validated before inference. |
| **B. Match the original MQTTset export** | Best path to reproduce the training input dtypes, missing-value conventions, TShark field formatting, and timestamp precision. | Requires identifying and reproducing the original capture/export process and TShark version/settings. May not cover new payloads or genuinely new timing values. | Yes, if the original representation can be reproduced and new data falls within the frozen vocabulary. |
| **C. Retrain with suitable preprocessing** | Can treat timings numerically and define an explicit approach for payload and categorical fields, with a proper held-out evaluation. | Changes the model and its evaluation; needs approval, new artifacts, and an evaluation protocol. | No; it creates a new model version. |
| **D. Handle continuous/high-cardinality features differently** | Addresses exact-float timing categories and near-unique payload categories at their source; can reduce brittle vocabulary lookups. | Requires a new preprocessing design and retraining; payload feature engineering may discard information and must be justified empirically. | No, not for changes to how these features are encoded. |
| **E. Hybrid** | First reproduce source types and safely normalize only proven equivalent discrete formats; separately redesign timing and payload handling if compatibility still fails. | Requires strict separation of compatibility fixes from model changes and versioned evaluation. | Partly: representation-only corrections may preserve the baseline; feature-encoding changes require a new model. |

**Recommended path:** first reproduce the original MQTTset export for the
discrete TShark fields and determine the exact timestamp precision. Only then
consider narrowly tested normalization for demonstrably equivalent hexadecimal
or boolean representations. Do not round timing values or map unknown MQTT
payloads to existing categories. If timing or payload values remain genuinely
unseen, pursue a separately versioned preprocessing/model redesign with
training and held-out evaluation.

## Exact next implementation steps

1. Capture or obtain a small original MQTTset export for the same packets and
   compare its raw columns, pandas dtypes, nulls, and category values with
   TShark 4.6.9 output. Record the exact exporter/TShark configuration.
2. Verify hexadecimal equivalence for `tcp.flags`, `mqtt.conack.flags`,
   `mqtt.conflags`, and `mqtt.hdrflags` by comparing parsed protocol values
   and confirming each normalized result exactly matches an existing saved
   category. Add tests for equivalent and non-equivalent values before
   implementing any conversion.
3. Determine whether `False`/`True` is an extraction-only spelling difference
   for each boolean feature. Convert only if the field's semantics and
   training representation are confirmed, with tests for missing, false,
   true, and invalid input.
4. Compare `tcp.time_delta` precision and computation against the original
   export. Do not quantize unless the original export demonstrates the exact
   same deterministic rounding rule.
5. Keep unknown `mqtt.msg` payloads rejected under this model. If the desired
   application must accept new payloads or timing values, design and evaluate
   a new preprocessing/model version rather than changing the frozen encoder.
6. Re-run the saved encoder on every proposed change before calling any record
   model-compatible; then test predictions through the existing API. Keep this
   21-row legitimate capture separate from attack-detection evaluation.

## Changes and checks in this investigation

- Changed `src/feature_validator.py` to load the actual `categories` dictionary,
  fail visibly when model vocabularies cannot be loaded, mirror the saved
  encoder's categorical membership test, and count rejected rows.
- Added tests in `tests/test_feature_validator.py` for the serialized
  dictionary shape, fail-closed behavior, missing-value filling, and unseen
  categories.
- No model, preprocessing, training data, feature order, API, or evaluation
  artifacts were changed.
- Full Python suite: **54 passed**. Pytest also reported an existing Starlette
  deprecation warning and cache-directory access warnings in this environment.
- Real PCAP validator check against the extracted CSV: **21 records, 0 valid,
  21 incompatible**, with unseen values reported across the 33 columns in the
  strict string-valued CSV read used by the extractor CLI.
