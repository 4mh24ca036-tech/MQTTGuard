# PREDICTION MISMATCH INVESTIGATION

**Scope:** read-only investigation of three manual single-row predictions.
**Baseline:** `models/rf_baseline_seed7/20261015_151127/` — not retrained, not rewritten, not reordered.
**Endpoint under test:** existing `POST /predict` (unchanged).
**Date of run:** 2026-11-14.

Nothing in the application or the model was modified by this investigation. The only file
written is this report; a temporary Playwright capture spec was created to record the exact
browser payload and was deleted afterwards. All model artifacts still carry the original
`10/15/2026 3:32:11 PM` timestamps.

---

## 0. Observed vs reproduced behaviour

The three reported observations were reproduced exactly, end-to-end, through the actual
dashboard UI (Chromium, `npm run dev` proxy → FastAPI on `127.0.0.1:8000`):

| Input | UI "PREDICTED CLASS" | class id | Reproduced |
| --- | --- | --- | --- |
| `bruteforce.csv`, data row 100 | Bruteforce | 0 | yes |
| `flood.csv`, data row 100 | Legitimate | 3 | yes |
| `malaria.csv`, data row 300 | Legitimate | 3 | yes |

So the observation is real and reproducible. The question is *where* it comes from.

Short answer: **not from the CSV importer and not from the API.** All three rows are pure
TCP segments with `tcp.len = 0`; the dataframe the dashboard builds is byte-for-byte the
vector the frozen pipeline was trained on for that row, and the frozen model returns these
classes on that vector. For `flood.csv` row 100 the saved baseline even recorded the same
answer (`y_pred = 3`) in its own held-out evaluation file.

---

## 1. Expected category of each source CSV

The MQTTset raw CSVs are class-specific files. The class is carried by the **file name**
in the source dataset layout, never by a column.

Evidence chain (all pre-existing, all read-only):

1. `recovery/mqqset_original/Data/README.md`, lines 31–50 — the repository is organised in
   six class folders that the CSV folder mirrors: *Legitimate, SlowITe, Bruteforce,
   Malformed data, Flooding, DoS attack*.
2. `models/rf_baseline_seed7/20261015_151127/preprocessing.py`, lines 19–22 — the training
   configuration states the mapping explicitly:

   ```python
   SOURCES = [
       ('legitimate_1w.csv', 'legitimate'), ('slowite.csv', 'slowite'),
       ('malaria.csv', 'dos'), ('malformed.csv', 'malformed'),
       ('flood.csv', 'flood'), ('bruteforce.csv', 'bruteforce'),
   ]
   ```

3. `models/rf_baseline_seed7/20261015_151127/dataset_manifest.json` — per file: `label`,
   `rows`, `source_row_offset`, `sha256`.
4. `recovery/mqqset_original/code/parser/rawparsing_normal.py`, lines 50–70 — each CSV is
   read individually; the class becomes the `target` column later
   (`processingdata_ml.py` uses `df['target']`), i.e. labels were *added* downstream, the
   raw files never had them.
5. **Byte-identity check** — the `sha256` of the five local class CSVs matches the manifest
   exactly, so the local files *are* the training inputs:

   ```
   bruteforce.csv True
   flood.csv      True
   malaria.csv    True
   malformed.csv  True
   slowite.csv    True
   ```

6. Row counts also match the manifest: `flood.csv` 613, `bruteforce.csv` 14,501,
   `malaria.csv` 130,223.

**Authoritative mapping**

| File | Source class | class id | Rows | sha256 (first 16) |
| --- | --- | --- | --- | --- |
| `legitimate_1w.csv` | legitimate | 3 | 11,915,716 | `0f4d4efe7e7d2e23` |
| `slowite.csv` | slowite | 5 | 9,202 | `5fc04fd8837b71f9` |
| `malaria.csv` | dos | 1 | 130,223 | `da998001a8422e95` |
| `malformed.csv` | malformed | 4 | 10,924 | `205a9af1677605ae` |
| `flood.csv` | flood | 2 | 613 | `a2db82ddf1a6176f` |
| `bruteforce.csv` | bruteforce | 0 | 14,501 | `7c8b60b1d8908b9b` |

Therefore: row 100 of `bruteforce.csv` → expected **bruteforce** (observation correct);
row 100 of `flood.csv` → expected **flood** (observation wrong); row 300 of `malaria.csv`
→ expected **dos** (observation wrong).

---

## 2. Does the manual importer select the correct 33 model features?

**Yes.** Selection is by header *name*, not by column position.

`dashboard/src/csvTools.ts` (`mapCsvSample`, lines 150–199):

```ts
const headerIndexes = new Map(headers.map((header, index) => [header, index]));
const missingColumns = features.filter((feature) => !headerIndexes.has(feature.name)).map(...);
if (missingColumns.length) throw new Error(`CSV is missing required model features: ...`);
...
const sourceValue = row[headerIndexes.get(feature.name)!];
```

Evidence:

- All five class CSVs checked (`bruteforce`, `flood`, `malaria`, `malformed`, `slowite`)
  contain **60 columns** (tshark frame/eth/ip/tcp fields), of which all **33** model features
  are present — `set(features.json) - columns == 0` for each. `legitimate_1w.csv` (3.3 GB) was
  deliberately not scanned. The other 27 columns are ignored, as intended.
- Files missing a required column are refused with an explicit error instead of being
  silently shifted.
- The captured browser payload contains exactly 33 keys, no extras, no renames (see §4).

---

## 3. Feature ordering vs the saved `features.json`

**Identical.**

| Source | Content |
| --- | --- |
| `models/.../features.json` | JSON list, 33 names, `tcp.flags` first |
| `dashboard/src/modelMetadata.ts` | `modelFeatures` array, 33 entries |

Direct comparison of the two name arrays returned:

```
33 33 true
```

Additionally the order cannot silently corrupt the prediction, because the frozen encoder
stores its vocabularies in a dict keyed by feature name
(`preprocessing.py`, `FrozenCategoryEncoder.categories`), and
`backend/model.py::predict_class` rebuilds the frame as
`{name: feature_values[name] for name in artifacts.features}` — i.e. `features.json` order —
before a single-row `pipeline.predict`. The encoder keys equal `features.json` in content and
the forest reports `n_features_in_ = 33`.

---

## 4. Values loaded by the dashboard vs values sent to the backend

### 4.1 Raw CSV cells (read directly with Python's `csv` module)

**`bruteforce.csv`, data row 100** — ip 192.168.1.90:55417 → 192.168.1.91:1883

```
tcp.flags='0x00000011'  tcp.time_delta='0.000101000'  tcp.len='0'   (all mqtt.* cells empty)
```

**`flood.csv`, data row 100** — ip 10.16.100.73:1883 → 192.168.1.100:42859

```
tcp.flags='0x00000010'  tcp.time_delta='0.000002000'  tcp.len='0'   (all mqtt.* cells empty)
```

**`malaria.csv`, data row 300** — ip 192.168.1.90:54546 → 192.168.1.91:1883

```
tcp.flags='0x00000010'  tcp.time_delta='0.000032000'  tcp.len='0'   (all mqtt.* cells empty)
```

For all three rows **30 of the 33 model features are blank**; the only observed values are
`tcp.flags`, `tcp.time_delta`, `tcp.len`.

### 4.2 Exact payload the browser sent (captured via `page.on("request")`)

```
bruteforce row 100:
{"features":{"tcp.flags":"0x00000011","tcp.time_delta":0.000101,"tcp.len":0,
 "mqtt.conack.flags":0, ... 30 more features all 0 ... ,"mqtt.willtopic_len":0}}

flood row 100:
{"features":{"tcp.flags":"0x00000010","tcp.time_delta":0.000002,"tcp.len":0,
 "mqtt.conack.flags":0, ... 30 more features all 0 ... ,"mqtt.willtopic_len":0}}

malaria row 300:
{"features":{"tcp.flags":"0x00000010","tcp.time_delta":0.000032,"tcp.len":0,
 "mqtt.conack.flags":0, ... 30 more features all 0 ... ,"mqtt.willtopic_len":0}}
```

### 4.3 Loaded → sent comparison

* The three observed cells are preserved with full numeric precision
  (`"0.000101000"` → `0.000101`, `"0.000002000"` → `0.000002`, `"0.000032000"` → `0.000032`);
  `tcp.flags` is sent as an exact string from the saved vocabulary.
* The 30 blank cells are replaced by `0` and the UI says so explicitly:

  > "Blank CSV cells were mapped to 0 per the saved preprocessing (these are not observed
  > source values): mqtt.conack.flags, … mqtt.willtopic_len."

* Row alignment is correct: the streaming parser returns the *N*th data record, and for these
  three files the newline count equals `rows + 1` (bruteforce 14,502; flood 614; malaria
  130,224), so there are no blank lines or quoted newlines to shift the index. The captured
  `tcp.flags` / `tcp.time_delta` for each case match `pandas.read_csv(...).iloc[N-1]` exactly.

**Verdict:** the backend receives the same 33 values that the training pipeline would build
for that row (observed values preserved, absent values → `0`).

---

## 5. Dashboard prediction vs direct prediction with the same saved model

Direct call on the same row, `pipeline.predict_proba` over a frame read by
`pandas.read_csv(..., low_memory=False)` (the training read path):

| Case | Dashboard | Direct model (top-3 probabilities) | API `class_id` |
| --- | --- | --- | --- |
| bruteforce 100 | Bruteforce | `bruteforce 0.8644`, `malformed 0.1356`, `dos 0.0` | 0 |
| flood 100 | Legitimate | `legitimate 0.9990`, `dos 0.0010`, `bruteforce 0.0` | 3 |
| malaria 300 | Legitimate | `legitimate 0.7290`, `dos 0.2543`, `malformed 0.0131` | 3 |

**They agree in all three cases.** The dashboard adds no distortion.

**Independent confirmation from the baseline itself.** `split_indices.npz` +
`test_predictions.npz` were queried for the global row ids
(`source_row_offset + row - 1`):

| Case | Global row | Split | `y_true` | `y_pred` |
| --- | --- | --- | --- | --- |
| bruteforce 100 | 12,066,777 | train | – | – (not scored) |
| flood 100 | 12,066,164 | **test** | 2 (flood) | **3 (legitimate)** |
| malaria 300 | 11,924,917 | train | – | – (not scored) |

For the one row that is in the baseline's own held-out split, the saved prediction file
already says *legitimate* for a row whose label is *flood* — the exact output the dashboard
showed. The other two rows were seen during training, so their outputs show what the fitted
forest does with that vector even in-sample.

---

## 6. Missing-value → zero handling

### 6.1 What the frozen pipeline does

`models/rf_baseline_seed7/20261015_151127/preprocessing.py` (`FrozenCategoryEncoder.transform`):

```python
values = frame[name]
values = values.astype(object)
values = values.fillna(0)                                   # <-- absence becomes 0
codes = pd.Categorical(values, categories=self.categories[name]).codes
```

### 6.2 What the dashboard does

`dashboard/src/modelMetadata.ts`, lines 61–63 — every feature except `tcp.flags` is given
`missingFillValue: 0`:

```ts
export const features: ModelFeature[] = modelFeatures.map((feature) =>
  feature.name === "tcp.flags" ? feature : { ...feature, missingFillValue: 0 },
);
```

`dashboard/src/csvTools.ts`, lines 168–174 — blank cell → that fill value; and
`App.tsx::makePayloadValue` (lines 480–503) converts the resulting text to a JSON number.

**Net effect for these files: identical to the encoder's `fillna(0)`.** The blank→0 decision
is made once, in the browser, instead of inside the pipeline; the value that reaches
`pd.Categorical` is the same integer `0`.

### 6.3 Three real differences that must be documented

1. **`tcp.flags` has no fill value on purpose.** Its saved vocabulary is
   `['0x00000002','0x00000004','0x00000010','0x00000011','0x00000012','0x00000014','0x00000018','0x00000019']` —
   no `0`. A blank `tcp.flags` therefore cannot be encoded at all: the form refuses to submit
   ("Enter a value for all features") and `POST /predict/batch` rejects such a row with
   `Unseen category in tcp.flags: [0]`. This is correct behaviour, not a bug.
2. **`0` means "field absent" but is indistinguishable from a genuine zero.** The vocabularies
   literally contain the absence code as a category: `mqtt.hdrflags` has 14 categories
   including the integer `0`; `mqtt.msg` has 49,962 including `0`. Meanwhile values such as
   `mqtt.qos = 0` (QoS 0), `mqtt.conflag.cleansess = 0` and `mqtt.retain = 0` are genuine
   observations. Absence and a legitimate zero collapse into one code. This is a property of
   the frozen baseline (verified present at training time), not something the dashboard
   introduces.
3. **Number/string inference differs between the two input paths.** The dashboard decides
   per *value* (`decimalNumber.test(value)`), pandas decides per *column* (whole-column dtype
   inference). Consequence on `data/Data/FINAL_CSV/test30_reduced.csv`, whose mixed columns
   contain unpadded numeric text next to hex text: pandas keeps `'0'` as a *string*, which the
   frozen vocabulary does not contain. A 300-row sample of that file gives **300 rejected,
   0 classified**, with reasons:

   ```
   "Unseen category in mqtt.conack.flags: ['0']"
   "Unseen category in mqtt.conflags: ['0']"
   ```

   The dashboard would instead coerce `'0'` → `0` and classify the row. This discrepancy is
   **not** triggered by the three observed rows (they contain no MQTT cells at all), but it
   means the single-row page and the batch page do not accept exactly the same files.

---

## 7. Genuine misclassification or input-representation problem?

**Verdict: genuine model output on a representation that carries almost no class signal —
not an importer, ordering, or API defect.**

### 7.1 These rows have no MQTT layer at all

All three rows have `tcp.len = 0`, i.e. a TCP segment with an empty payload. An MQTT PDU
cannot exist inside it, so all 21 `mqtt.*` features are structurally *not applicable* and are
imputed to `0`. The classification is therefore made from **3 of 33 features**:
`tcp.flags`, `tcp.time_delta`, `tcp.len`.

The three captures:

| Case | tcp.flags | tcp.time_delta | tcp.len | Remaining 30 features |
| --- | --- | --- | --- | --- |
| bruteforce 100 | `0x00000011` (FIN, ACK) | 0.000101 | 0 | 0 (imputed) |
| flood 100 | `0x00000010` (ACK) | 0.000002 | 0 | 0 (imputed) |
| malaria 300 | `0x00000010` (ACK) | 0.000032 | 0 | 0 (imputed) |

### 7.2 Splitting the sample by MQTT presence (first 300 rows per file)

Rows were grouped by "all 21 `mqtt.*` features empty" and scored with the frozen pipeline
(the batch path on the same 300-line slices reports 0 rejections, so all rows are scorable):

| File | Rows without MQTT layer | Predictions | Rows with MQTT layer | Predictions |
| --- | --- | --- | --- | --- |
| bruteforce | 240 | 201 bruteforce, 20 legitimate, 13 malformed, 6 dos | 60 | 58 bruteforce, 2 malformed |
| flood | 152 | **145 legitimate**, 3 bruteforce, 2 dos, 1 slowite, 1 flood | 148 | **146 flood**, 1 slowite, 1 legitimate |
| malaria | 105 | 47 legitimate, 31 bruteforce, 23 dos, 2 malformed, 2 slowite | 195 | **190 dos**, 5 malformed |

The pattern is unambiguous: when an MQTT PDU is present the model is accurate (96.7% / 98.6% /
97.4%); when it is absent the model falls back to TCP-only behaviour and answers *legitimate*
for 95% of the flood rows and 45% of the malaria rows. The three observed rows all belong to
the second group. `flood.csv` row 100 is one of the 145.

### 7.3 This matches the baseline's own published metrics

`classification_report.json` (held-out split of the saved run):

| Class | Precision | Recall | Support |
| --- | --- | --- | --- |
| legitimate | 0.9975 | 0.99996 | 3,574,908 (98.6% of test) |
| dos | 0.9867 | 0.7867 | 38,984 |
| flood | 1.0000 | **0.4530** | 181 |
| bruteforce | 0.6921 | 0.8174 | 4,342 |
| malformed | 0.8126 | 0.5941 | 3,205 |
| slowite | 0.8736 | 0.6196 | 2,734 |

The baseline already misses ~55% of flood rows at evaluation time, with perfect precision —
it only says "flood" when it is sure. Row 100 simply falls in the missed half.

### 7.4 Why it fails

1. **Structural absence.** A zero-length TCP segment is not an MQTT message; 21 features are
   N/A. The ACK pattern from a flooding broker is indistinguishable, in this feature space,
   from legitimate ACK traffic.
2. **Missingness collapsed into `0`.** Absence and a real zero share one code (§6.3), so the
   forest cannot learn "no MQTT layer" as its own state.
3. **Extreme class imbalance.** 98.6% of the evaluation rows are legitimate; a vector with no
   MQTT information defaults toward the majority class.

None of these are fixable in the dashboard, and fixing them requires feature/preprocessing
changes to the baseline — out of scope by instruction.

---

## 8. Why "Dataset label: Unknown" appears for a class-specific file

**By design, and correct.** The label is not in the file.

`dashboard/src/csvTools.ts`:

```ts
const recognizedLabelColumns = new Set(["label", "class", "class_name", "attack", "attack_type", "target"]);
...
const labelIndexes = headers.map(...).filter(({ header }) => recognizedLabelColumns.has(header));
const labelIndex = labelIndexes.length === 1 ? labelIndexes[0].index : -1;
const groundTruth = labelIndex >= 0 && row[labelIndex] !== "" ? row[labelIndex] : "Unknown";
```

The raw MQTTset CSVs contain **only tshark field columns** (60 in these copies) and no label
column of any kind — the class is encoded purely by the file name (§1). Therefore
`groundTruth` is `"Unknown"`, and the UI states the reason verbatim:

> `Dataset label: Unknown · no unambiguous recognized label value`

with the predicted class shown separately ("PREDICTED CLASS / DATASET LABEL" are distinct
fields, `App.tsx` lines 671–681). A row-level label is never invented.

Two corroborating facts:

* A file that *does* carry a label column is detected — `data/Data/FINAL_CSV/test30_reduced.csv`
  has `target` and the batch page reports "Label column detected: `target`".
* Ambiguity is also handled: if two recognized label columns are present, the value is
  treated as "Unknown" rather than guessed (one of the batch unit tests covers exactly this).

The real gap is therefore **presentation**, not correctness: the file name *does* identify the
dataset's class, and today the UI throws that provenance away.

---

## 9. Proposed filename → class metadata mapping (proposal only — not implemented)

Source of truth: `dataset_manifest.json` (`label`) and `preprocessing.py::SOURCES`. Both agree
with the dataset README folder layout.

```json
{
  "source": "models/rf_baseline_seed7/20261015_151127/dataset_manifest.json + preprocessing.py::SOURCES",
  "note": "Dataset-level provenance only. This is not a per-row target column.",
  "files": {
    "legitimate_1w.csv": { "class": "legitimate", "class_id": 3, "rows": 11915716 },
    "slowite.csv":       { "class": "slowite",    "class_id": 5, "rows": 9202 },
    "malaria.csv":       { "class": "dos",         "class_id": 1, "rows": 130223 },
    "malformed.csv":     { "class": "malformed",   "class_id": 4, "rows": 10924 },
    "flood.csv":         { "class": "flood",       "class_id": 2, "rows": 613 },
    "bruteforce.csv":    { "class": "bruteforce",  "class_id": 0, "rows": 14501 }
  }
}
```

Display rules (must be enforced wherever this is surfaced):

1. Match only the exact basename, case-insensitive. No fuzzy or substring matching — never
   guess a class for an unknown filename.
2. Label it as **dataset-level**: e.g. `Dataset source class: flood (file-name provenance; no
   per-row target column)`.
3. Never write it into `target`, never merge it with the prediction, and keep it visually
   separate from "PREDICTED CLASS". The existing separation of prediction vs label must stay.
4. If a recognized label column also exists and disagrees with the filename provenance, show
   both and flag the conflict; the column wins for row-level labelling.
5. In result exports, use a distinct column name (e.g. `dataset_source_class`) so it can never
   be mistaken for a ground-truth target.

---

## 10. Findings

| # | Question | Verdict |
| --- | --- | --- |
| F1 | Expected category per source CSV | `bruteforce.csv`→bruteforce(0), `flood.csv`→flood(2), `malaria.csv`→dos(1); local files are byte-identical (sha256) to the training inputs |
| F2 | Importer selects the correct 33 features | **Yes** — by header name, missing columns refused, 27 extra columns ignored, exactly 33 keys sent |
| F3 | Feature ordering vs `features.json` | **Identical** (33/33, same order); encoder is name-keyed, so order cannot silently corrupt |
| F4 | Loaded values vs sent values | Identical for observed cells (full precision); 30 blanks → `0`, disclosed in the UI; row index alignment verified |
| F5 | Dashboard vs direct model | **Identical** in all three cases; for `flood` row 100 the same answer is stored in the baseline's own `test_predictions.npz` (`y_true=2`, `y_pred=3`) |
| F6 | Missing→zero handling | Faithful to training (`fillna(0)`), with three caveats: no fill for `tcp.flags`; absence and true zero share the code `0`; per-value vs per-column type inference makes `/predict` and `/predict/batch` accept different files |
| F7 | Misclassification or representation problem | **Genuine model behaviour on MQTT-less rows** (3 of 33 features informative), consistent with the baseline's own flood recall of 0.453. Not an importer/API defect |
| F8 | "Dataset label: Unknown" | Correct and intentional — the raw CSVs carry no label column; the class exists only as file-name provenance |

Secondary finding (outside the three rows): `data/Data/FINAL_CSV/*` files are rejected
*entirely* by `POST /predict/batch` because their mixed columns hold unpadded numeric text
(`'0'`), which the frozen vocabulary does not contain (sample: 300/300 rejected). The
single-row page would coerce those to `0` and classify. The two input paths are not yet
consistent.

---

## 11. Recommended fixes (none implemented)

Ordered by value, all without retraining or touching the baseline:

1. **Add the filename→class provenance table** (§9) to the dashboard, displayed as
   *dataset-level* metadata. Removes the misleading "Unknown" without inventing a target.
2. **Warn when a row has no MQTT layer.** After "Load row", if all 21 `mqtt.*` features are
   blank, show: "No MQTT layer in this row (tcp.len = 0). The prediction uses only 3 TCP
   features and is unreliable for MQTT attack classes." Attach the same notice to the result
   card. This is the honest fix for exactly the three reported cases.
3. **Align the two input paths.** Have the single-row importer preserve raw text for `mixed`
   features (letting the frozen encoder decide), or at minimum surface the number/string
   coercion it performs, so `/predict` and `/predict/batch` accept/reject the same rows.
4. **Document the limitation in the submission:** single-row demos should use rows that carry
   an MQTT PDU. Verified examples (15 of 21 `mqtt.*` fields present, classified correctly):
   `bruteforce.csv` data row 4 → bruteforce, `flood.csv` data row 4 → flood,
   `malaria.csv` data row 21 → dos. Quote the flood/dos recall figures alongside the headline
   accuracy.
5. **Future work (requires an API change, so out of scope now):** expose `predict_proba`
   alongside the class so low-evidence predictions such as `malaria` row 300
   (legitimate 0.729 vs dos 0.254) are visibly uncertain instead of presented as certain.

---

## Appendix A — Reproduction commands (read-only)

```powershell
# A1. Verified mapping + byte identity with the training inputs
.venv\Scripts\python.exe -c "import hashlib,json;M={x['file'].split('/')[-1]:x['sha256'] for x in json.load(open('models/rf_baseline_seed7/20261015_151127/dataset_manifest.json'))};[print(n,hashlib.sha256(open('data/Data/CSV/'+n,'rb').read()).hexdigest()==M[n]) for n in ['bruteforce.csv','flood.csv','malaria.csv','malformed.csv','slowite.csv']]"

# A2. Direct prediction with probabilities for the three rows
.venv\Scripts\python.exe -c "import pandas as pd;from backend.model import load_artifacts as L;a=L();p=a.pipeline;m={v:k for k,v in a.label_mapping.items()};R=[('bruteforce',99),('flood',99),('malaria',299)];fn=lambda f,i:sorted({m[x]:round(float(y),4) for x,y in zip(p.classes_,p.predict_proba(pd.read_csv('data/Data/CSV/'+f+'.csv',low_memory=False).iloc[[i]][a.features])[0])}.items(),key=lambda t:-t[1])[:3];print([(f,i+1,fn(f,i)) for f,i in R])"

# A3. MQTT-present vs MQTT-absent split (first 300 rows per file)
.venv\Scripts\python.exe -c "import pandas as pd;from backend.model import load_artifacts as L;a=L();p=a.pipeline;m={v:k for k,v in a.label_mapping.items()};M=[c for c in a.features if c[:4]=='mqtt'];
for f in ['bruteforce','flood','malaria']:
 d=pd.read_csv('data/Data/CSV/'+f+'.csv',low_memory=False,nrows=300)[a.features];k=d[M].isna().all(axis=1);q=pd.Series(p.predict(d)).map(m);print(f,'noMQTT',int(k.sum()),dict(q[k].value_counts()),'withMQTT',int((~k).sum()),dict(q[~k].value_counts()))"

# A4. Baseline's own held-out record for flood row 100
.venv\Scripts\python.exe -c "import numpy as np;s=np.load('models/rf_baseline_seed7/20261015_151127/test_predictions.npz');i=s['raw_row_index'];t=s['y_true'];p=s['y_pred'];[print(n,[[int(t[k]),int(p[k])] for k in np.where(i==o+d)[0]]) for n,o,d in [('bruteforce',12066678,99),('flood',12066065,99),('malaria',11924918,299)]]"

# A5. Exact browser payload (temporary Playwright spec capturing page.on("request");
#     identical selectors: getByLabel("CSV file"), getByLabel("Data row"),
#     button "Load row", button "Classify traffic"; spec deleted after use)
```

## Appendix B — Integrity statement

* No retraining, no `fit`, no object written into `models/`.
* `frozen_pipeline.joblib`, `random_forest.joblib`, `preprocessing.joblib` and every JSON in
  the run directory still carry `10/15/2026 3:32:11 PM` / `3:32:10 PM`.
* `POST /predict` and `backend/model.py::predict_class` were not modified.
* The dashboard, `csvTools.ts`, `modelMetadata.ts` and the batch endpoint were not modified.
* One temporary Playwright spec was added to capture the browser request and then deleted;
  the Vite instance it started on port 4173 was stopped afterwards (the pre-existing dev server
  on 5173 and the API on 8000 were left running).
