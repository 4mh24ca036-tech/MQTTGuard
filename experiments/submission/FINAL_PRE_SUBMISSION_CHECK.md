# MQTTGuard — Final Pre-Submission Check

Scope: the four issues raised after the CSV batch demonstration (`malformed.csv` 10,924 / 3,656 /
7,268 / 0 / 0 and `test30_reduced.csv` 99,290 / 61,911 / 37,379 / 0 / 0). Only these four were
investigated. No interface redesign, no new feature, no change to the saved model, its
preprocessing, the API contracts, the batch pipeline or the dataset files.

Everything below is reproducible with the commands in each section. Two new read-only measurement
scripts and one new browser test were added; two frontend files and one stylesheet were edited.

| # | Issue | Status | Code change |
|---|-------|--------|-------------|
| 1 | Stale results during processing | Confirmed and fixed | `dashboard/src/pages/analyse.tsx`, `dashboard/src/styles.css` |
| 2 | Malformed MQTT eligibility | Investigated, no defect in the shipped data, behaviour documented | none |
| 3 | Try a sample / Guided manual analysis | Verified as genuine predictions | none |
| 4 | Regression | Backend 147 passed, frontend unit 62 passed, e2e 19 passed, build clean | one new e2e test |

---

## 1. Stale results during processing

### 1.1 What the code did before the fix

`StartAnalysisPage` held the last result in `run` and rendered it with `{run && <RunResult run={run} />}`.
All four entry points only touched that state when an analysis **finished**:

| Entry point | State set when the analysis starts | Result replaced |
|---|---|---|
| Try a sample (`SampleMethod.analyse`) | `setBusyId(sample.id)` | only on completion |
| Upload network data (`UploadMethod.analyse`) | `setAnalysing(true)` | only on completion |
| Guided manual analysis (`GuidedMethod.submit`) | `setSubmitting(true)` | only on completion |
| Advanced Tools (`AdvancedToolsPage.submit`) | `setSubmitting(true)` | only on completion |

`RunResult` also never displayed the file it belonged to: the summary panel
(`VerdictPanel`), the metric cards, the distribution and the table carried no source name, and the
only place a file name appeared was the footnote time stamp and the separate *file selector* in the
upload panel.

### 1.2 Could it confuse users? Yes — two ways

1. **During processing.** A 99,290-row file takes about 11 s (measured: 10.67 s – 11.34 s for
   `test30_reduced.csv` in `experiments/submission/eligibility_recall_measurement.json`). For that
   whole window the previous file's numbers stayed on screen underneath a panel that already showed
   the new file name (`SELECTED FILE test30_reduced.csv`). The summary text "10,924 records…" reads
   as if it described the file being processed.
2. **After choosing a different file but before pressing Analyze.** The panel showed
   `test30_reduced.csv` while the view below still showed the `malformed.csv` result. Nothing on
   screen contradicted that reading, because the result block had no file name of its own.

### 1.3 Fix (implemented: clear on start, plus a source line)

Both options allowed by the brief are combined, because each covers a case the other does not.

* **Cleared when a new analysis begins.** `StartAnalysisPage` gained `begin()`, passed as `onStart`
  to the three input methods; each calls it *after* its own validation succeeds and immediately
  before the request is sent, so a rejected file or an invalid form still does not destroy the
  visible result. `AdvancedToolsPage.submit` sets `run` to `null` at the same point.
* **Every rendered result names its own source.** `RunResult` now starts with a
  `RESULT FOR <file> · <n> data rows · Processed <time>` row (`.result-source`), so a result that is
  on screen is never ambiguous even if the file selector changes afterwards.

Trade-off, stated plainly: if the new request fails, the previous inline result is gone and only the
error is shown. Nothing is lost permanently — the completed run was already pushed into
**Analysis History** (`App.tsx`, last 20 runs, each card labelled with its file name), so the earlier
numbers stay reachable while the failure is visible.

### 1.4 Test evidence

New browser test `tests/e2e/dashboard.spec.ts: "a new analysis clears the previous result while it
runs"`: produces a sample-row result, holds `/predict/batch` open for 2 s with `page.route`, then
asserts

* `.batch-progress` is visible (the new run is in flight),
* `.verdict-panel` and `.result-table` have count 0 (the old result is gone, not merely ignored),
* after completion `.result-source` contains `flood.csv` and **not** `bruteforce.csv`.

Result: passed, in the 19-test suite that finished in 31.3 s (section 4).

---

## 2. Malformed MQTT eligibility

### 2.1 The rule that is actually applied

`backend/eligibility.py` uses only `tcp.len` and the 30 `mqtt.*` features of the saved schema:

| Condition | Status | Reported as an MQTT classification? |
|---|---|---|
| `tcp.len = 0`, no MQTT field | `no_payload` | no |
| `tcp.len = 0`, MQTT field present | `invalid_mqtt` | no |
| `tcp.len > 0`, no MQTT field | `payload_without_mqtt` | no |
| `tcp.len > 0`, any MQTT field | `mqtt` | yes |
| `tcp.len` missing | `undetermined` | yes (flagged unknown) |

None of these rows is dropped. A not-eligible row keeps its row number, its status, a written
reason, **and the model's own output**: `backend/batch.py` stores `prediction` on the record and
counts it in `ineligible_prediction_counts`; `dashboard/src/records.ts` exports it as
`model_prediction` with the explanation "…which is not reported as an MQTT attack classification."

### 2.2 The four categories the brief asked to separate, measured

MQTTset `malformed.csv` (verified against `dataset_manifest.json` in section 4) and its capture,
processed with TShark 4.6.9 — the same tool that produced the CSVs:

| Category | malformed.csv rows | malformed.pcap frames |
|---|---|---|
| TCP segment with zero payload | **7,268** | **7,268** |
| TCP payload + decoded MQTT | **3,656** | **3,656** |
| TCP payload, no decoded MQTT | **0** | **0** |
| Confirmed malformed MQTT traffic | 3,656 decoded PDUs (msgtype 1/2/3/4/5/8/9/14) | same frames |

* End-to-end `analyse_csv` on `data/Data/CSV/malformed.csv` reproduces the demonstration exactly:
  `total 10,924 · classified 3,656 · not eligible 7,268 · rejected 0 · errors 0`, the accounting
  identity holds, `eligibility_counts = {mqtt 3,656, no_payload 7,268, payload_without_mqtt 0,
  invalid_mqtt 0, undetermined 0}`, and all 7,268 not-eligible records are present in
  `summary.records` with a prediction attached.
* `tshark -Y "tcp.len > 0 and not mqtt"` on `recovery/mqqset_original/Data/PCAP/malformed.pcap`
  returns **0 frames**: in this capture every payload-bearing segment was decoded as MQTT.
  `tshark -Y "_ws.malformed"` also returns **0 frames** — TShark does not consider any packet in the
  MQTTset *malformed* capture malformed. "Malformed" there is a dataset-level label
  (suspicious/invalid field values), not a dissector failure.
* The remaining not-eligible 7,268 rows are therefore **empty segments**, i.e. the first category:
  no MQTT PDU can exist in a segment with no data.

The other class CSVs (same measurement, `backend.eligibility.assess_frame`):

| File | Rows | Zero payload | Payload + MQTT | Payload, no MQTT |
|---|---|---|---|---|
| bruteforce.csv | 14,501 | 11,580 | 2,921 | 0 |
| flood.csv | 613 | 310 | 303 | 0 |
| malformed.csv | 10,924 | 7,268 | 3,656 | 0 |
| slowite.csv | 9,202 | 6,146 | 2,032 | **1,024** |
| malaria.csv | 130,223 | 36,906 | 93,317 | 0 |

`slowite.csv` is the only shipped file where payload exists without a decoded MQTT layer; all 1,024
rows have `tcp.flags = 0x00000018` (PSH+ACK), i.e. real data segments. In the demo's second file the
same situation appears 406 times (`test30_reduced.csv`: 404 from slowite, 2 from legitimate); those
rows are reported as `payload_without_mqtt` and counted, not removed.

### 2.3 Where the rule *does* exclude a payload that could be malformed traffic

Five single-segment payloads were built with `text2pcap` on port 1883 and pushed through the same
TShark field extraction:

| Payload | TShark `-Y mqtt` | Rule status | Wireshark `_ws.malformed` |
|---|---|---|---|
| Truncated CONNECT (`10 0c`, 8 of 12 declared bytes) | 0 frames | `payload_without_mqtt` | 0 |
| Random bytes (`ff fe …`) | 0 frames | `payload_without_mqtt` | 0 |
| `GET / HTTP/1.1` on port 1883 | 0 frames | `payload_without_mqtt` | 0 |
| CONNECT with protocol name `MQTX` | 0 frames | `payload_without_mqtt` | 0 |
| Reserved message type 0 (`00 00`) | **1 frame, `mqtt.msgtype = 0`** | `mqtt` | 0 |

Reading: a PDU whose fixed header can be read *is* decoded even when its content is invalid
(reserved type 0 is decoded and becomes eligible), and invalid field values in an otherwise complete
PDU — the case the MQTTset malformed class actually contains — are decoded and classified. Only
payloads whose header cannot be parsed, or whose protocol name is not `MQTT`, produce no MQTT layer
at all; TShark does not even mark them malformed. Those rows are then reported as
`payload_without_mqtt` — visible, counted, with the model's guess retained — instead of being
classified.

So: **the rule can exclude genuinely malformed MQTT traffic, but it does not in any shipped MQTTset
file, and excluded rows are reported rather than silently discarded.**

One related caveat, measured on the golden fixtures: a PDU split across segments yields one
continuation segment with payload and no MQTT layer (`FIX-02_tcp_fragmented_pdu`: 6 frames, 4 zero
payload, 1 decoded, 1 `payload_without_mqtt`). That row is a fragment of traffic already represented
by the decoded frame, so no information about the PDU is lost, but it is counted as not eligible.

### 2.4 A larger discard risk than the eligibility rule, outside the dashboard

`src/extract_pcap.py` defaults to `--display-filter mqtt` (line 89). An undecodable payload never
becomes a CSV row at all when that tool is used with its defaults, so the batch accounting cannot
report it. The dashboard itself does not call this tool — users upload CSVs — but the PCAP→CSV path
is more aggressive than the eligibility rule.

Recommendation, deliberately **not** implemented here: extract with `--display-filter tcp` and let
the existing `payload_without_mqtt` accounting report those rows. It changes the extraction contract
used by `tests/test_feature_extractor.py` and by the phase 3b capture plan, so it is a decision for
that work rather than a fix inside this review.

Neither change was made to the rules themselves: no row was re-classified, nothing was relabelled as
malformed, and no model output was suppressed differently.

Evidence files: `experiments/submission/malformed_eligibility_probe.py` and
`experiments/submission/malformed_eligibility_probe.json`.

---

## 3. Try a sample and Guided manual analysis

### 3.1 What the code does

| Method | Request built by | Sent to | Rendered from |
|---|---|---|---|
| Try a sample | `buildPayloadFromCsv(sample.values)` (`payload.ts`) | `POST /predict` | the API response only |
| Guided manual analysis | `buildPayload(values, {})` (`payload.ts`) | `POST /predict` | the API response only |
| Advanced Tools | `buildPayload(values, valueKinds)` | `POST /predict` | the API response only |
| Upload CSV | raw file body | `POST /predict/batch` | the API response only |

`samples.ts` stores a `modelPrediction` per card, but a search of `dashboard/src` shows it is **never
rendered**: the only uses are the type declaration and the four literals. No card can show a canned
answer; the class on screen always comes from the live endpoint.

### 3.2 Verification performed (live, not by inspection)

`experiments/submission/verify_input_methods.mjs` loads the dashboard's own
`samples.ts`, `payload.ts`, `eligibility.ts` and `modelMetadata.ts` (no re-implementation), rebuilds
both request bodies, posts them, and posts the same row through `/predict/batch`:

| Sample | Values equal CSV cells | Eligibility | Recorded | Sample path | Guided path | Batch path |
|---|---|---|---|---|---|---|
| bruteforce.csv row 4 | yes (33/33) | `mqtt` | bruteforce | bruteforce (200) | bruteforce (200) | bruteforce, classified |
| flood.csv row 4 | yes (33/33) | `mqtt` | flood | flood (200) | flood (200) | flood, classified |
| malaria.csv row 21 | yes (33/33) | `mqtt` | dos | dos (200) | dos (200) | dos, classified |
| bruteforce.csv row 100 | yes (33/33) | `no_payload` | bruteforce | bruteforce (200) | bruteforce (200) | bruteforce, **not_eligible** |

`all_values_match_csv`, `all_predictions_match_recorded`, `all_bodies_identical`,
`all_batch_paths_agree`: all true. The two input methods produce byte-identical bodies for identical
text, and single-row and batch results agree on both the class and the eligibility verdict.

Two honest details about the sample path:

* 15 of the 33 features are blank in samples 1–3 (30 in row 100). They are sent as the saved
  missing-value placeholder `0`, which is exactly what the frozen encoder does with an empty CSV cell
  (`fillna(0)` in the saved `preprocessing.py`), so the sample, guided and batch paths agree by
  construction.
* The fourth card (`bruteforce.csv` row 100) is a deliberate negative example: `tcp.len = 0`, so the
  model returns `bruteforce` but the tool reports **not eligible** instead of calling it an attack.
  That card is the only "educational" element, and it is labelled as such on screen.

### 3.3 Verdict

Both are genuine predictions produced by the saved model through the live API. No part of the
sample or guided flow fabricates, omits or pre-fills a result. The guided form's value validation is
also real: a blank `tcp.flags` or a value outside the saved vocabulary is reported as an error
instead of being coerced (existing browser tests
"the guided form refuses a value the saved schema cannot hold" and
"a blank TCP flags value in the guided form is reported, not invented" still pass).

---

## 4. Regression

### 4.1 Results

| Check | Command | Result |
|---|---|---|
| Backend tests | `.venv\Scripts\python.exe -m pytest backend/tests -q` | **86 passed** in 21.05 s |
| Backend tests | `.venv\Scripts\python.exe -m pytest tests -q` | **49 passed** in 3.47 s |
| Backend tests | `.venv\Scripts\python.exe -m pytest experiments -q` | **12 passed** in 11.40 s |
| | **Total** | **147 passed**, 339 warnings |
| Frontend unit | `npm test` (dashboard) | **62 pass, 0 fail** |
| Type check | `npx tsc -b --force` | exit 0 |
| Production build | `npm run build` | 45 modules; CSS 45.26 kB, JS 309.26 kB |
| Browser tests | `node node_modules/@playwright/test/cli.js test` | **19 passed (31.3 s)** |

Run details worth recording:

* The backend suite was executed directory by directory. A single-process run of all three
  directories stalled on this machine (7.2 GB RAM, about 0.3 GB free at the time; the process
  stopped consuming CPU at 41 s). Each directory run is clean, and together they cover exactly the
  same 147 tests. The trailing `PermissionError` on
  `%TEMP%\pytest-of-ACER\pytest-current` comes from pytest's own temporary-directory cleanup, not
  from a test; it is why the pipeline reports exit code 1 despite "147 passed".
* The first browser run reported 18 passed and 1 failure whose message was
  `browserContext.close: ENOENT … test-results\.playwright-artifacts-0\…zip` — an artifact-write
  error caused by a **second, stale Playwright runner** (left over from an interrupted attempt)
  writing into the same `test-results` directory. After stopping that runner and deleting the stale
  directory, the clean run is 19/19. No application assertion was involved.
* Servers were started before the run (`uvicorn backend.main:app --port 8000` and
  `vite --port 4173`) so that Playwright reused them; the dev server is required because only it
  proxies `/predict` (`npm run preview` does not).

### 4.2 Preservation evidence

| Item | Evidence |
|---|---|
| Saved baseline model | `models/rf_baseline_seed7/20261015_151127/*` all still `10/15/2026 3:32 PM`; `random_forest.joblib` sha256 `A4B77FD2…BE2062B`, `preprocessing.joblib` sha256 `DF48E7C5…71171952` |
| Original preprocessing | `preprocessing.py` / `preprocessing.joblib` unchanged (same timestamps and hash); 111+ warnings in the suite originate inside the saved file, i.e. it is the file being exercised |
| Datasets | verified against `dataset_manifest.json`: sha256 match for `bruteforce.csv`, `flood.csv`, `malformed.csv`, `malaria.csv`, `slowite.csv`; `legitimate_1w.csv` size match (3,303,925,599 bytes; hash skipped above 1 GB) |
| Existing API contracts | `POST /predict` (`{"features": {...}}` → `{"prediction", "class_id"}`) and `POST /predict/batch?file_name=…` (raw `text/csv`) exercised live in section 3 with unchanged shapes; 86 backend API/batch tests pass |
| Existing batch processing | demo numbers reproduced end to end on `malformed.csv` (10,924 / 3,656 / 7,268 / 0 / 0, identity true) and on record for `test30_reduced.csv` (99,290 / 61,911 / 37,379 / 0 / 0) |
| Backend source | `backend/*.py` untouched in this review (`batch.py` 12:05 PM, `eligibility.py` 11/14, `model.py` 11/14) |

---

## 5. Files added or changed in this review

| File | Change |
|---|---|
| `dashboard/src/pages/analyse.tsx` | previous result cleared when an analysis starts (four entry points); `RunResult` now names its own source file, row count and time |
| `dashboard/src/styles.css` | one rule, `.result-source { margin-bottom: 12px; }` |
| `dashboard/tests/e2e/dashboard.spec.ts` | new test "a new analysis clears the previous result while it runs" (suite 18 → 19) |
| `experiments/submission/malformed_eligibility_probe.py` | new: CSV split, PCAP split, boundary payloads, end-to-end reproduction of `malformed.csv` |
| `experiments/submission/malformed_eligibility_probe.json` | new: its output |
| `experiments/submission/verify_input_methods.mjs` | new: live verification of the sample and guided input methods |
| `experiments/submission/input_method_verification.json` | new: its output |
| `experiments/submission/FINAL_PRE_SUBMISSION_CHECK.md` | this report |

Not changed: `backend/**`, `models/**`, `data/**`, `recovery/**`, `src/**`, `tests/**`, the dashboard's
other pages, `catalog.ts` metrics, `samples.ts`, `records.ts`, `api.ts`, `playwright.config.ts`.

## 6. Open items that are known and deliberately untouched

1. `src/extract_pcap.py` defaults to `--display-filter mqtt`, so undecodable payloads never reach a
   CSV (section 2.4). Recommendation recorded, code unchanged.
2. A not-eligible row shows the model's guess only in the downloaded CSV and in
   `ineligible_prediction_counts`, not in the on-screen table's "Model prediction" column. This is
   intentional (the column must not present a TCP-level guess as an MQTT result) and was left as is.
3. Clearing the inline result on start means a failed request leaves no inline result; the run stays
   in Analysis History (section 1.3).
4. The browser suite needs `uvicorn` + `vite dev` already running on this machine, because a
   PowerShell pipeline around the Playwright CLI keeps waiting for server child processes.

## 7. Conclusion

The two reported batch runs are explained and no longer ambiguous: `malformed.csv` and
`test30_reduced.csv` account for every row exactly once, the not-eligible rows are empty TCP
segments (plus, in `test30_reduced.csv`, 406 slowite/legitimate segments that carry data but no
decoded MQTT and are reported as such). Malformed MQTT traffic is not hidden by the eligibility rule
in any shipped file: every payload-bearing segment of the malformed capture is decoded, classified
and, when the class is wrong, visibly counted. The one defect found — a previous result surviving
under a newly selected file — is fixed and covered by a browser test. The regression suite is green:
147 backend tests, 62 frontend unit tests, 19 browser tests, a clean type check and build, with the
saved model, preprocessing, datasets and API contracts verified unchanged.
