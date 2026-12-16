# MQTTGuard — User Experience and Prediction Reliability Report

**Scope:** the dashboard redesign and the prediction-reliability work requested for MQTTGuard.
**Model:** the existing saved artifacts in `models/rf_baseline_seed7/20261015_151127/`
(`frozen_pipeline.joblib`), random forest, seed 7, 33 features, 6 classes.
**Change policy:** nothing was retrained, re-tuned, re-ordered or rewritten. The saved
model files still carry their original timestamps (15 October 2026), the feature order and
the category vocabularies are untouched, and both existing endpoints keep their contracts.

All numbers in this report were produced by running the code in this repository. The two
scripts that regenerate them are named in the sections that use them.

---

## 1. Purpose and scope

The dashboard previously showed two things and left the user to reconcile them: a model
class, and nothing else. Two problems followed:

1. A row with no MQTT message at all still received a confident-looking class name, so the
   dashboard could present a TCP-level guess as a confirmed MQTT attack.
2. Uploading a derived CSV could refuse rows, but the refusal was one error message against
   the whole file, with no way to tell which rows were affected or why.

This work does three things:

* it decides, per row, whether the record carries enough MQTT evidence for an MQTT-specific
  result, and reports the model output separately from that decision;
* it accounts for every uploaded row exactly once, with the row number preserved;
* it rebuilds the interface around those two facts, without removing any working feature.

The constraint throughout was that the classifier must not change. Only what surrounds the
classifier changed.

## 2. What the investigation established

`experiments/submission/PREDICTION_MISMATCH_INVESTIGATION.md` examined three manual results
that looked wrong: `bruteforce.csv` row 100 predicted *Bruteforce*, `flood.csv` row 100 and
`malaria.csv` row 300 predicted *Legitimate*.

Re-checking the three rows against the source files:

| file | data row | `tcp.len` | `mqtt.msgtype` |
| --- | ---: | ---: | --- |
| `bruteforce.csv` | 100 | 0 | absent |
| `flood.csv` | 100 | 0 | absent |
| `malaria.csv` | 300 | 0 | absent |

All three are bare TCP segments. They carry no payload, therefore no MQTT message. The model
was doing what it was trained to do — it always returns one of six classes — but the
dashboard was reporting that class as if the row had been recognised as MQTT traffic. The
defect was in the presentation layer, not in the classifier, and "the label is unknown" was a
provenance gap, not a modelling one.

Three measured facts came out of that investigation and are the basis of the eligibility
rules:

* `tcp.len == 0` never co-occurs with a decoded MQTT field: 0 rows across the `bruteforce`,
  `flood`, `malaria`, `slowite` and `malformed` class files.
* `mqtt.msgtype` is present exactly when tshark decoded an MQTT PDU, and the saved
  vocabulary never contains message type `0`.
* `slowite.csv` is the only class file containing TCP payload without a decoded MQTT layer:
  1,024 rows.

## 3. Packet eligibility: the five states

`backend/eligibility.py` implements five states from existing feature columns only
(`tcp.len` plus the 30 `mqtt.*` fields the model already consumes). No new field, no new
capture, no guessing.

| status | user-facing label | rule | treated as an MQTT verdict? |
| --- | --- | --- | --- |
| `mqtt` | MQTT message present | `tcp.len > 0` and at least one MQTT field is observed | yes |
| `no_payload` | No TCP payload | `tcp.len == 0` and no MQTT field | no |
| `payload_without_mqtt` | Payload without decoded MQTT | `tcp.len > 0` and no MQTT field | no |
| `invalid_mqtt` | Inconsistent MQTT evidence | `tcp.len == 0` but MQTT fields are present | no |
| `undetermined` | MQTT eligibility unknown | `tcp.len` missing or unreadable | no |

`undetermined` deliberately keeps `eligible = true`: when the tool cannot check, it says so
rather than quietly downgrading the row.

How often each state occurs in the original class files, measured by
`experiments/submission/eligibility_recall_measurement.py`:

| file | rows | classified | not eligible | rejected | no payload | payload, no MQTT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `bruteforce.csv` | 14,501 | 2,921 | 11,580 | 0 | 11,580 | 0 |
| `flood.csv` | 613 | 303 | 310 | 0 | 310 | 0 |
| `malaria.csv` | 130,223 | 93,317 | 36,906 | 0 | 36,906 | 0 |
| `malformed.csv` | 10,924 | 3,656 | 7,268 | 0 | 7,268 | 0 |
| `slowite.csv` | 9,202 | 2,032 | 7,170 | 0 | 6,146 | 1,024 |

(`legitimate_1w.csv` is 3.15 GB and is not re-read by that script; the held-out figures in
section 11 cover it through the saved predictions.)

The consequence is worth stating plainly: in `bruteforce.csv` only 2,921 of 14,501 rows carry
a decoded MQTT message. Four rows out of five in that file cannot support an MQTT verdict at
all, no matter what the classifier says about them.

## 4. Separation of model output, MQTT eligibility and interpretation

Every result — single row, sample, uploaded file — now carries three separate fields:

* **MQTT eligibility** — the state from section 3, with its own explanation;
* **Model prediction** — the saved pipeline's class, always present when the row could be
  scored, including for rows that are not eligible;
* **Status** — `Classified`, `Not eligible`, `Rejected` or `Error`, i.e. what the tool is
  willing to say about the row.

For a row with `tcp.len == 0` the table therefore shows the class *and* the words
"No TCP payload", and the explanation reads: *"The model still returns a class, but it is a
TCP-level guess, not an MQTT attack classification."* The class is kept because it is useful
for technical review; it is never presented as a confirmed MQTT attack.

The three single-row verdict headlines are:

* eligible and scored — *"This record carried a decoded MQTT message and was classified."*
* not eligible — *"This record could not support an MQTT classification."*
* refused — the frozen encoder's own message, with the row number kept.

## 5. Batch accounting: every record exactly once

`backend/batch.py` was rewritten so a summary always satisfies

```
classified + not_eligible + rejected + error == total_records
```

where `classified` means *MQTT-eligible and predicted*, and `not_eligible` means *predicted
but without MQTT evidence*. The two used to be one number called "records".

Measured on the 99,290-row held-out sample `data/Data/FINAL_CSV/test30_reduced.csv`:

```
99,290 rows = 61,911 classified + 37,379 not eligible + 0 rejected + 0 errors
              (36,973 no payload, 406 payload without MQTT)
```

Measured on `flood.csv`: `613 rows = 303 classified + 310 not eligible + 0 rejected`.

Every record also keeps:

* its **row number** — 1-based data row in the uploaded file, unchanged by chunking;
* the **target label** of that row, only when the file has an unambiguous label column
  (`label`, `class`, `class_name`, `attack`, `attack_type`, `target`) — shown in its own
  column, never merged into the prediction;
* the **dataset category** derived from the file name (section 7);
* the **eligibility state** and the model prediction;
* the **rejection reason**, verbatim, when the frozen encoder refused the values.

Refusals are collected separately (`rejected` / `rejected_truncated`) so a file with a few
bad cells does not lose the other 99% of its rows. The endpoint still reports
`processing_seconds`, `records_per_second`, `chunk_size`, `label_column` and the
`normalised_values` counts.

## 6. CSV input consistency and schema-driven canonicalisation

The same record could be represented differently depending on which CSV it came from:

| raw class CSV cell | derived `FINAL_CSV` cell | saved vocabulary holds |
| --- | --- | --- |
| (empty) | `0` | `0` (number) |
| `31` | `31.0` | `31` (text) |
| (empty) | `0.0` | `0` (number) |

`backend/canonicalize.py` rewrites a text cell **only when the saved vocabulary contains the
exact category the cell denotes**, and rewrites it into that category. Values the model never
saw are left untouched, so they are still refused with the frozen encoder's own message
("Unseen category in tcp.flags: [...]") instead of being forced through the model.

Measured on `test30_reduced.csv`:

| feature | cells rewritten | why |
| --- | ---: | --- |
| `mqtt.conflags` | 98,225 | `"0"` means the numeric fill category |
| `mqtt.conack.flags` | 98,224 | same |
| `mqtt.protoname` | 98,225 | same |
| `mqtt.msg` | 51,984 | `"31.0"` → `"31"`, a real saved category |
| `mqtt.hdrflags` | 37,379 | same |

The result: **0 rejected rows** on that file. Before this change the same file was refused
wholesale by the frozen encoder on its first unseen token — the rows were fine, the
representation was not.

Because the canonicaliser sits in front of both `/predict` and `/predict/batch`, a record
cannot classify differently depending on which path it took. Both the backend unit tests and
the frontend unit tests assert this.

Numeric-looking categoricals keep their saved type. `mqtt.conflags = "0x00000002"` stays a
string because the vocabulary holds that exact string, while `mqtt.conflags = "0"` becomes
the number `0`. A blank `tcp.flags` is refused rather than filled: the saved vocabulary has
no empty flag value, so the tool says *"tcp.flags is blank and the saved vocabulary has no
empty value; the model cannot classify this row."*

## 7. Dataset provenance

`dashboard/src/provenance.ts` maps the six documented file names to a category, taken from
`models/.../dataset_manifest.json` and `recovery/mqqset_original/Data/README.md`:

| file | dataset category | rows in the source file |
| --- | --- | ---: |
| `legitimate_1w.csv` | Legitimate | 11,915,716 |
| `slowite.csv` | Slowite | 9,202 |
| `malaria.csv` | DoS | 130,223 |
| `malformed.csv` | Malformed | 10,924 |
| `flood.csv` | Flood | 613 |
| `bruteforce.csv` | Bruteforce | 14,501 |

The mapping is dataset-level and is displayed with the exact caution:

> This category describes the source dataset. It is not an independently verified label for
> every individual record.

Unknown file names produce **Not identified**. Derived splits such as `train70.csv` or
`test30_reduced.csv` are never attributed to a single class. A separate target column, when
present, is shown in its own column and labelled "Target label (from file)". File name,
target column and prediction are three different things and are shown as such.

## 8. The redesigned interface

The heading is **MQTTGuard — Network Traffic Security Analysis** and the description is
*"Analyze network traffic and identify patterns that may indicate suspicious MQTT activity."*
Navigation has seven sections:

| section | purpose |
| --- | --- |
| Overview | what the tool does, the three-step reading (packet eligibility → model output → interpretation), backend status, a glance at the saved evaluation |
| Start Analysis | the three input methods |
| Analysis History | runs from this session, newest first, each expandable to its full result |
| Model Performance | saved metrics, the class-imbalance note, the eligibility comparison, per-class metrics and the confusion matrix |
| Attack Categories | the six classes in plain language, each with its recall and source dataset |
| Advanced Tools | the technical 33-feature form and both API contracts |
| About MQTTGuard | what it can and cannot determine, limitations, how to run it |

Nothing was removed: health polling, the sample loader, `/predict`, `/predict/batch`, the
distribution chart, the per-class metrics, the confusion matrix and the download all still
exist. At ≤820 px the sidebar collapses and a horizontal mobile navigation bar appears, so
every section stays reachable on a phone.

## 9. The three input methods (and Advanced Tools)

**Try a sample.** Four verified rows, each the exact cell text of one data row from a class
CSV, so the result is reproducible by loading the same row from the same file:

| sample | file · data row | expectation |
| --- | --- | --- |
| Bruteforce connection attempt | `bruteforce.csv` · 4 | MQTT present, classified Bruteforce |
| Flooding connection attempt | `flood.csv` · 4 | MQTT present, classified Flood |
| Denial-of-service connection attempt | `malaria.csv` · 21 | MQTT present, classified DoS |
| TCP segment with no MQTT message | `bruteforce.csv` · 100 | no TCP payload, not eligible |

The fourth card is there on purpose: it demonstrates the difference between a model output
and an MQTT verdict.

**Upload network data.** A feature CSV is validated before any request (`Select a .csv
file.`), the dataset category and its caution appear as soon as the file is chosen, and the
run shows an elapsed-time progress line while the request is in flight. The summary is the
five counts plus the reconciliation sentence; the table has row number, dataset category,
MQTT eligibility, model prediction, status and explanation, and the download keeps the same
row numbers.

**Guided manual analysis.** Four plain-language sections (TCP, connection, packet, will)
covering all 33 features. A live preview shows the MQTT eligibility before anything is sent,
blank cells are described as "sent as the saved placeholder `0`", and only values the saved
schema can hold are offered. Nothing is invented: an unsupported value, a fractional
`tcp.len` or a blank `tcp.flags` stops the run with a readable message naming the feature.

**Advanced Tools.** The original technical form is kept, with all 33 fields, both API
contracts, and a CSV row importer that loads data row *n* of a file into the form.

## 10. Results presentation and export

Each run shows the verdict panel, six metric cards (total, classified, not eligible,
rejected, errors, legitimate share), a class distribution over classified rows, the detailed
table, and — when there are refusals — a separate rejection list with row numbers.

The export is a CSV named after the analysed file (`flood-predictions.csv`) with the columns

```
row_number, dataset_category, target_label, mqtt_eligibility, model_prediction, status, explanation
```

Rows keep their original numbers, so a spreadsheet row can be traced back to the uploaded
file. Explanations containing commas or quotes are quoted and escaped. The table itself is
capped at 200 rows for display; the counts and the export always cover the whole file.

## 11. Model performance and the eligibility effect

The saved evaluation is unchanged, and the dashboard states it accurately:

| metric | value |
| --- | ---: |
| accuracy | 0.9968 |
| weighted F1 | 0.9966 |
| macro F1 | 0.7764 |
| balanced accuracy | 0.7118 |
| accuracy of a "legitimate" majority classifier | 0.9864 |
| held-out rows | 3,624,354 |

Per class, from `classification_report.json` (support in brackets):

| class | precision | recall | F1 |
| --- | ---: | ---: | ---: |
| Legitimate (3,574,908) | 0.9975 | 0.99996 | 0.9987 |
| Bruteforce (4,342) | 0.6921 | 0.8174 | 0.7495 |
| DoS (38,984) | 0.9867 | 0.7867 | 0.8754 |
| Flood (181) | 1.0000 | 0.4530 | 0.6236 |
| Malformed (3,205) | 0.8126 | 0.5941 | 0.6864 |
| Slowite (2,734) | 0.8736 | 0.6196 | 0.7250 |

98.6% of the held-out rows are legitimate, so accuracy on its own says very little. That is
why the dashboard leads with per-class recall and balanced accuracy.

**The eligibility effect.** Splitting each attack class by whether the row carries a decoded
MQTT message changes the picture completely. Measured by joining the saved
`test_predictions.npz` back to the class CSVs through `raw_row_index` and
`dataset_manifest.json` (`experiments/submission/eligibility_recall_measurement.py`;
49,446 attack rows joined, legitimate handled through the saved predictions):

| class | held-out rows | with an MQTT message | recall, all rows | recall, MQTT rows |
| --- | ---: | ---: | ---: | ---: |
| Bruteforce | 4,342 | 892 | 81.74% | 99.22% |
| DoS | 38,984 | 27,822 | 78.67% | 99.98% |
| Flood | 181 | 83 | 45.30% | 98.80% |
| Malformed | 3,205 | 1,083 | 59.41% | 98.06% |
| Slowite | 2,734 | 649 | 61.96% | 96.76% |

In words: when a row carries a decoded MQTT message, the saved model recalls these classes
at 96.8% or better. The low all-row recalls are dominated by rows that carry no MQTT
message — exactly the rows the model cannot answer for.

The same script also runs the 99,290-row sample through the `/predict/batch` code path end to
end, which reproduces the pattern independently:

| class | rows | MQTT rows | recall, all rows | recall, MQTT rows |
| --- | ---: | ---: | ---: | ---: |
| Legitimate | 49,639 | 31,166 | 100.00% | 100.00% |
| Bruteforce | 4,351 | 899 | 84.51% | 99.22% |
| DoS | 39,077 | 27,879 | 80.27% | 100.00% |
| Flood | 184 | 90 | 48.37% | 98.89% |
| Malformed | 3,278 | 1,082 | 62.90% | 98.98% |
| Slowite | 2,761 | 795 | 62.84% | 98.87% |

Overall on that sample: 88,568 of 99,290 correct (89.20%) if every row is counted, and
61,883 of 61,911 correct (99.95%) if only the rows that carry an MQTT message are counted.
The two bases differ (this file is a reduced, roughly balanced sample), and both are labelled
in the interface.

## 12. Testing

Everything below was run, not planned.

| suite | command | result |
| --- | --- | --- |
| backend | `.venv\Scripts\python.exe -m pytest -q` | **147 passed** (108.6 s) |
| frontend unit | `npm test` (in `dashboard/`) | **62 passed, 0 failed** |
| end-to-end | `node node_modules/@playwright/test/cli.js test` | **18 passed** (33.2 s) |
| types | `npx tsc -b --force` | exit 0 |
| build | `npm run build` | 45 modules, 308.81 kB JS (93.23 kB gzip), 45.23 kB CSS |

Backend coverage (`backend/tests/`, `tests/`): the `/health`, `/predict` and `/predict/batch`
contracts; the five eligibility states and their rule boundaries; batch accounting including
the reconciliation identity; canonicalisation of fill tokens, integer text, hex strings and
unsupported values; and the feature extractor/validator suites. The eligibility cases are
shared with the frontend through `backend/tests/fixtures/eligibility_cases.json`, so the
Python and TypeScript implementations cannot drift apart.

Frontend unit coverage (`dashboard/tests/`): CSV parsing and preview limits, eligibility and
provenance, the text-to-payload builder (33 features exactly once, blank handling, hex,
unsupported enums, mixed-type features), and the run model (single-row, batch, rejected,
export integrity, row-number preservation, quoting).

End-to-end coverage (`dashboard/tests/e2e/dashboard.spec.ts`): the hero and its description,
all seven sections, backend health through the Vite proxy, the six category cards, a sample
row that is classified as MQTT, a sample row with no MQTT message, the analysis history,
uploading `flood.csv` (613 records, progress line, full reconciliation, download named
`flood-predictions.csv`), a two-row CSV with one refused row and a target column, a non-CSV
upload, the guided form's live preview, an unsupported value, a blank `tcp.flags`, the
advanced 33-field form with a TCP-only row, a simulated API error, the performance page's
eligibility comparison, the backend-offline state, and the mobile layout.

No existing test was deleted to make anything pass. Two assertions were corrected while
writing the new suite because they described the old behaviour (the sample row that has no
payload is *not eligible*, not "classified"), and the history card's text is uppercased by
CSS, so the assertion is now case-insensitive.

## 13. Protection of the saved model and existing behaviour

Verified after the work:

* `models/rf_baseline_seed7/20261015_151127/` — `frozen_pipeline.joblib`,
  `random_forest.joblib`, `preprocessing.joblib`, `metrics.json`, `run_config.json`,
  `features.json`, `label_mapping.json`, `split_indices.npz` and `test_predictions.npz` all
  still carry their 15 October 2026 timestamps.
* Feature order and vocabularies are read from the saved artifacts at startup and are never
  rewritten; the canonicaliser only maps text onto an existing category.
* `/health`, `/predict` and `/predict/batch` keep their shapes. `/predict` still returns
  `{"prediction", "class_id"}`; `/predict/batch` keeps every previous field and adds
  `mqtt_eligible_records`, `ineligible_prediction_counts`, `eligibility_counts` and
  `normalised_values`.
* No dataset file was modified. The `data/` and `recovery/` CSVs are read-only inputs.
* No value is filled in, invented or forced: unsupported categories are refused, and a blank
  cell is only replaced by the placeholder the model itself was trained with (`0`), which is
  reported in `imputed` for single rows and `normalised_values` for batches.

## 14. Known limitations and what the tool does not claim

* **It does not read live traffic or PCAP files.** It classifies feature rows — CSV files in
  the model's 33-column schema, or values typed into the form. `pcap` extraction exists in
  `src/extract_pcap.py` but is not part of this interface.
* **A class is a model output, not a security verdict.** There is no confidence score, no
  severity and no incident decision. A "Bruteforce" prediction is a pattern match against the
  training data, not proof of an attack.
* **Rows without an MQTT message cannot support an MQTT verdict.** The tool now says so
  instead of hiding it, but it cannot fix the underlying gap: 11,580 of the 14,501 rows in
  `bruteforce.csv` have no payload at all.
* **The class names come from dataset files.** Flood recall of 45.30% over all rows is a
  property of that capture, not of MQTT flooding in general.
* **The eligibility rules are heuristics over tshark's decoded fields.** They are derived
  from measurements on these six files; a different capture tool or field naming would need
  the rules re-checked.
* **`legitimate_1w.csv` is not re-analysed** by the measurement script (3.15 GB); its figures
  come from the saved predictions.
* **The interface is a research prototype.** It is honest about uncertainty, which makes it
  less convenient than a tool that just prints a label — by design.

---

## Final summary

**What works.** Uploading a feature CSV classifies every row with the saved model, accounts
for each row exactly once, and shows row number, dataset category, MQTT eligibility, model
prediction, status and explanation, with a downloadable CSV that keeps those row numbers.
Rows without a decoded MQTT message are marked *Not eligible* and are never presented as MQTT
attack classifications. Derived CSVs that previously failed on representation now classify
(0 rejected on `test30_reduced.csv`, 99,290 rows). The three plain-language input methods and
the preserved technical form all produce the same summary and the same export. 147 backend
tests, 62 frontend unit tests and 18 end-to-end tests pass; the build and type check are clean.

**What does not work.** Rows with `tcp.len == 0` still receive a class from the model; the
tool labels it a TCP-level guess, but it cannot turn that class into an MQTT verdict. The
attack classes with few MQTT-bearing rows — bruteforce (892 of 4,342 held-out rows) and flood
(83 of 181) — remain weak over the whole class, whatever the dashboard shows. Live capture,
PCAP upload and confidence estimates are out of scope.

**How to start.**

```powershell
# backend (from the repository root)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# dashboard (in a second terminal)
cd dashboard
npm run dev            # http://127.0.0.1:5173, proxies /health and /predict to port 8000
```

**How to demonstrate.**

1. Open the dashboard: the overview explains the three-step reading and shows the backend as
   connected.
2. Start Analysis → *Try a sample* → "Bruteforce connection attempt": MQTT message present,
   classified Bruteforce.
3. The same page → "TCP segment with no MQTT message": *Not eligible*, "No TCP payload", the
   class still visible — this is the core of the redesign.
4. *Upload network data* → `data/Data/CSV/flood.csv`: 613 rows, the reconciliation sentence,
   303 classified / 310 not eligible, and a downloadable `flood-predictions.csv`.
5. Upload `data/Data/CSV/test30_reduced.csv`: 99,290 rows, 0 rejected, and the target column
   displayed separately from the predictions.
6. *Model Performance*: 0.9968 accuracy next to 0.7118 balanced accuracy, then the
   eligibility comparison (flood 45.30% over all rows, 98.80% over rows with an MQTT
   message).
7. *Guided manual analysis*: set TCP payload length to 0 and watch the eligibility preview
   change before anything is sent.

**Which CSVs to use.** `data/Data/CSV/flood.csv` (small, fast, mixed eligibility),
`data/Data/CSV/bruteforce.csv` (14,501 rows, 79% without payload),
`data/Data/CSV/test30_reduced.csv` (99,290 rows, all six classes, includes a `target`
column), and `data/Data/CSV/slowite.csv` (the only file with payload-without-MQTT rows).

**Known limitations.** As listed in section 14 — most importantly, a model output is not a
verified MQTT attack, and rows with no payload never will be.
