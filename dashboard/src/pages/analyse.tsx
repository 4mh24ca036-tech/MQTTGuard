/**
 * Start Analysis (three input methods) and Advanced Tools.
 *
 * Every method ends in the same `AnalysisRun`, so the summary, the detailed
 * table and the download look identical whichever way a record arrived.
 */

import { useEffect, useMemo, useState } from "react";
import { analyseBatchFile, predictSingle } from "../api.ts";
import {
  classOrder,
  formatCount,
  formatSeconds,
  percentOf,
  validateCsvFile,
} from "../batchTools.ts";
import type { DistributionBar } from "../batchTools.ts";
import { categoryInfo } from "../catalog.ts";
import {
  CautionNote,
  DatasetCaution,
  DistributionChart,
  ErrorNote,
  MetricCard,
  PageIntro,
  ResultTable,
  VerdictPanel,
} from "../components.tsx";
import { mapCsvSample, readCsvSample } from "../csvTools.ts";
import type { MappedCsvSample } from "../csvTools.ts";
import { assessEligibility, eligibilityLabels } from "../eligibility.ts";
import { guidedSections } from "../featureLabels.ts";
import { features } from "../modelMetadata.ts";
import type { ModelFeature } from "../modelMetadata.ts";
import { buildPayload, buildPayloadFromCsv } from "../payload.ts";
import type { ValueKind } from "../payload.ts";
import { datasetCategory } from "../provenance.ts";
import {
  downloadRun,
  runFromBatch,
  runFromRejected,
  runFromSingle,
} from "../records.ts";
import type { AnalysisRun } from "../records.ts";
import { mqttBearingSamples, sampleRows } from "../samples.ts";
import type { SampleRow } from "../samples.ts";

type Method = "sample" | "upload" | "manual";

/** Bars for the six saved classes, using classified records as the denominator. */
function runDistribution(run: AnalysisRun): DistributionBar[] {
  return classOrder.map((name) => {
    const count = run.predictionCounts[name] ?? 0;
    return { name, count, percent: percentOf(count, run.classified) };
  });
}

const guidedFieldCount = guidedSections.reduce((total, section) => total + section.fields.length, 0);

export function StartAnalysisPage({ onRun }: { onRun: (run: AnalysisRun) => void }) {
  const [method, setMethod] = useState<Method>("sample");
  const [run, setRun] = useState<AnalysisRun | null>(null);

  /**
   * Removes the inline result as soon as a new analysis starts, so a table from a
   * previous file can never be read as the outcome of the file being processed now.
   * The cleared run is not lost: it was already added to Analysis History.
   */
  const begin = () => setRun(null);

  const complete = (next: AnalysisRun) => {
    setRun(next);
    onRun(next);
  };

  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="START ANALYSIS"
        title="Start analysis"
        description="Three ways to get a result: send a verified sample row, upload a feature CSV, or describe one packet yourself."
        badge="3 INPUT METHODS"
      />

      <div className="method-tabs" role="tablist" aria-label="Input method">
        <button
          className={method === "sample" ? "selected" : ""}
          onClick={() => setMethod("sample")}
          role="tab"
          aria-selected={method === "sample"}
          type="button"
        >
          <strong>Try a sample</strong>
          <span>Real rows, no file needed</span>
        </button>
        <button
          className={method === "upload" ? "selected" : ""}
          onClick={() => setMethod("upload")}
          role="tab"
          aria-selected={method === "upload"}
          type="button"
        >
          <strong>Upload network data</strong>
          <span>Feature CSV, every row accounted for</span>
        </button>
        <button
          className={method === "manual" ? "selected" : ""}
          onClick={() => setMethod("manual")}
          role="tab"
          aria-selected={method === "manual"}
          type="button"
        >
          <strong>Guided manual analysis</strong>
          <span>Four sections, plain language</span>
        </button>
      </div>

      {method === "sample" && <SampleMethod onStart={begin} onComplete={complete} />}
      {method === "upload" && <UploadMethod onStart={begin} onComplete={complete} />}
      {method === "manual" && <GuidedMethod onStart={begin} onComplete={complete} />}

      {run && <RunResult run={run} />}
    </div>
  );
}

function SampleMethod({
  onStart,
  onComplete,
}: {
  onStart: () => void;
  onComplete: (run: AnalysisRun) => void;
}) {
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState("");

  const analyse = async (sample: SampleRow) => {
    setBusyId(sample.id);
    setError("");
    const eligibility = assessEligibility(sample.values).status;
    const payload = buildPayloadFromCsv(sample.values);
    if (!payload.ok) {
      onComplete(
        runFromRejected({
          method: "sample",
          fileName: sample.fileName,
          rowNumber: sample.rowNumber,
          datasetCategory: sample.datasetCategory,
          eligibility,
          reason: payload.reason,
        }),
      );
      setBusyId(null);
      return;
    }
    onStart();
    try {
      const { prediction, classId } = await predictSingle(payload.features);
      onComplete(
        runFromSingle({
          method: "sample",
          fileName: sample.fileName,
          rowNumber: sample.rowNumber,
          datasetCategory: sample.datasetCategory,
          targetLabel: null,
          eligibility,
          prediction,
          classId,
        }),
      );
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not reach the prediction API.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="panel method-panel">
      <div className="panel-heading">
        <div>
          <span className="section-kicker">VERIFIED SAMPLE ROWS</span>
          <h3>{mqttBearingSamples.length} rows that contain a decoded MQTT message</h3>
        </div>
        <span className="table-units">FROM THE CLASS CSVs</span>
      </div>
      <p className="method-lead">
        Each sample is the exact cell text of one data row from a class CSV, so the result can be
        reproduced by loading the same row from the same file. The fourth card is included on purpose:
        it carries no MQTT message and shows what the tool reports in that case.
      </p>
      <div className="sample-grid">
        {sampleRows.map((sample) => (
          <article className={`sample-card ${sample.mqttBearing ? "" : "muted"}`} key={sample.id}>
            <header>
              <h4>{sample.title}</h4>
              <span className={`sample-tag ${sample.mqttBearing ? "ok" : "warn"}`}>
                {sample.mqttBearing ? "MQTT message" : "No MQTT message"}
              </span>
            </header>
            <p>{sample.description}</p>
            <dl className="sample-facts">
              <div>
                <dt>Source</dt>
                <dd>
                  <code>{sample.fileName}</code> · data row {sample.rowNumber}
                </dd>
              </div>
              <div>
                <dt>Dataset category</dt>
                <dd>{categoryInfo(sample.datasetCategory)?.name ?? sample.datasetCategory}</dd>
              </div>
            </dl>
            <button
              className="button-primary"
              disabled={busyId !== null}
              onClick={() => void analyse(sample)}
              type="button"
            >
              {busyId === sample.id ? "Analyzing…" : "Analyze this row"} <span aria-hidden="true">→</span>
            </button>
          </article>
        ))}
      </div>
      {error && <ErrorNote>{error}</ErrorNote>}
    </section>
  );
}

function UploadMethod({
  onStart,
  onComplete,
}: {
  onStart: () => void;
  onComplete: (run: AnalysisRun) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [analysing, setAnalysing] = useState(false);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    if (!analysing) return;
    const startedAt = Date.now();
    setElapsed(0);
    const intervalId = window.setInterval(() => setElapsed((Date.now() - startedAt) / 1000), 250);
    return () => window.clearInterval(intervalId);
  }, [analysing]);

  const choose = (selected: File | null) => {
    setFile(selected);
    setError("");
  };

  const analyse = async () => {
    setError("");
    const validation = validateCsvFile(file);
    if (validation) {
      setError(validation);
      return;
    }
    if (!file) return;
    onStart();
    setAnalysing(true);
    try {
      const summary = await analyseBatchFile(file);
      onComplete(runFromBatch(summary));
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not reach the batch API.");
    } finally {
      setAnalysing(false);
    }
  };

  return (
    <section className="panel method-panel batch-upload">
      <div className="panel-heading">
        <div>
          <span className="section-kicker">NETWORK DATA</span>
          <h3>Upload a feature CSV</h3>
        </div>
        <span className="table-units">33 REQUIRED COLUMNS</span>
      </div>
      <div className="form-advisory">
        <span aria-hidden="true">i</span>
        <p>
          The file is sent to <code>/predict/batch</code>, processed in chunks and never written to
          disk. Every row is reported once: classified, not eligible, rejected, or a processing error.
        </p>
      </div>
      <div className="batch-upload-controls">
        <label className="csv-file-control">
          <span>CSV file</span>
          <input
            type="file"
            accept=".csv,text/csv"
            disabled={analysing}
            onChange={(event) => choose(event.target.files?.[0] ?? null)}
          />
        </label>
        <button className="button-primary" disabled={analysing} onClick={() => void analyse()} type="button">
          {analysing ? "Analyzing…" : "Analyze file"} <span aria-hidden="true">→</span>
        </button>
        <button className="button-subtle" disabled={analysing || !file} onClick={() => choose(null)} type="button">
          Clear
        </button>
      </div>
      <div className="batch-file-status">
        <span>
          SELECTED FILE <strong>{file ? file.name : "none"}</strong>
        </span>
        <span>{file ? `${formatCount(file.size)} bytes` : "Waiting for a CSV"}</span>
        <span className="batch-validation">
          {file ? (validateCsvFile(file) ?? "Ready to analyze") : "No file selected"}
        </span>
      </div>
      {file && (
        <>
          <div className="batch-file-status">
            <span>
              DATASET CATEGORY <strong>{datasetCategory(file.name)}</strong>
            </span>
            <span>Derived from the file name only; unknown names stay “Not identified”.</span>
          </div>
          <DatasetCaution />
        </>
      )}
      {error && <ErrorNote>{error}</ErrorNote>}
      {analysing && (
        <div className="batch-progress" role="status">
          <span className="batch-spinner" />
          <span>Classifying records with the saved model… {formatSeconds(elapsed)} elapsed</span>
        </div>
      )}
      <CautionNote>
        Header names must match the saved feature names exactly. Column order does not matter; missing
        columns are reported instead of being invented.
      </CautionNote>
    </section>
  );
}

function GuidedMethod({
  onStart,
  onComplete,
}: {
  onStart: () => void;
  onComplete: (run: AnalysisRun) => void;
}) {
  const [values, setValues] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const preview = useMemo(() => assessEligibility(values), [values]);

  const update = (name: string, value: string) => {
    setValues((current) => ({ ...current, [name]: value }));
    setError("");
  };

  const submit = async () => {
    setError("");
    const payload = buildPayload(values, {});
    if (!payload.ok) {
      setError(payload.reason);
      return;
    }
    onStart();
    setSubmitting(true);
    try {
      const { prediction, classId } = await predictSingle(payload.features);
      onComplete(
        runFromSingle({
          method: "manual",
          fileName: "manual-entry",
          rowNumber: 1,
          datasetCategory: "Not identified",
          targetLabel: null,
          eligibility: preview.status,
          prediction,
          classId,
        }),
      );
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not reach the prediction API.");
    } finally {
      setSubmitting(false);
    }
  };

  const filled = guidedSections.flatMap((section) => section.fields).filter((field) => (values[field.name] ?? "").trim()).length;

  return (
    <section className="panel method-panel">
      <div className="panel-heading">
        <div>
          <span className="section-kicker">GUIDED MANUAL ANALYSIS</span>
          <h3>Describe one packet</h3>
        </div>
        <span className="table-units">
          {filled} / {guidedFieldCount} FEATURES FILLED
        </span>
      </div>
      <p className="method-lead">
        Fill in what the capture shows. Anything you leave blank is sent as the saved missing-value
        placeholder 0, exactly as a blank CSV cell is handled, and every such field is listed before
        the result. Nothing is filled in for you silently.
      </p>

      <div className={`eligibility-preview tone-${preview.eligible ? "green" : "amber"}`} role="status">
        <span className="section-kicker">THIS ROW WOULD BE REPORTED AS</span>
        <strong>{eligibilityLabels[preview.status]}</strong>
        <p>{preview.detail}</p>
      </div>

      {guidedSections.map((section) => (
        <fieldset className="guided-section" key={section.id}>
          <legend>{section.title}</legend>
          <p className="guided-description">{section.description}</p>
          <div className="guided-grid">
            {section.fields.map((field) => {
              const feature = features.find((item) => item.name === field.name);
              const known = feature ? validOptions(feature) : null;
              return (
                <label className={`guided-field ${field.key ? "key" : ""}`} key={field.name}>
                  <span className="guided-label">
                    {field.label}
                    {field.key && <i className="key-dot" title="Drives the MQTT eligibility verdict" />}
                  </span>
                  {known && known.length <= 20 ? (
                    <select
                      value={values[field.name] ?? ""}
                      onChange={(event) => update(field.name, event.target.value)}
                    >
                      <option value="">(blank → 0)</option>
                      {known.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="text"
                      value={values[field.name] ?? ""}
                      onChange={(event) => update(field.name, event.target.value)}
                      placeholder="blank → 0"
                    />
                  )}
                  <span className="guided-hint">
                    {field.hint} <code>{field.name}</code>
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>
      ))}

      {error && <ErrorNote>{error}</ErrorNote>}
      <div className="form-footer">
        <span>
          POST <code>/predict</code> · JSON scalars only
        </span>
        <div className="form-actions">
          <button className="button-subtle" onClick={() => { setValues({}); setError(""); }} type="button">
            Clear form
          </button>
          <button className="button-primary" disabled={submitting} onClick={() => void submit()} type="button">
            {submitting ? "Classifying…" : "Classify this packet"} <span aria-hidden="true">→</span>
          </button>
        </div>
      </div>
    </section>
  );
}

/** Saved categories rendered as selectable text, when the list is short enough. */
function validOptions(feature: ModelFeature): string[] | null {
  if (!feature.knownValues) return null;
  return feature.knownValues.map((value) => String(value));
}

export function AdvancedToolsPage({ onRun }: { onRun: (run: AnalysisRun) => void }) {
  const [values, setValues] = useState<Record<string, string>>({});
  const [valueKinds, setValueKinds] = useState<Record<string, ValueKind>>({});
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvRowNumber, setCsvRowNumber] = useState("1");
  const [sampleInfo, setSampleInfo] = useState<(MappedCsvSample & { fileName: string; rowNumber: number }) | null>(null);
  const [csvError, setCsvError] = useState("");
  const [loadingCsv, setLoadingCsv] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [run, setRun] = useState<AnalysisRun | null>(null);

  const groups = useMemo(
    () => [
      { title: "TCP FEATURES", prefix: "tcp.", exclude: null },
      { title: "MQTT CONNECTION", prefix: "mqtt.con", exclude: null },
      { title: "MQTT PACKET", prefix: "mqtt.", exclude: "mqtt.con" },
    ],
    [],
  );

  const changeValue = (name: string, value: string) => {
    setValues((current) => ({ ...current, [name]: value }));
    setError("");
  };

  const changeKind = (name: string, kind: ValueKind) => {
    setValueKinds((current) => ({ ...current, [name]: kind }));
  };

  const loadCsvRow = async () => {
    setCsvError("");
    setError("");
    const requestedRow = Number(csvRowNumber);
    if (!csvFile) {
      setCsvError("Choose a CSV file first.");
      return;
    }
    if (!Number.isInteger(requestedRow) || requestedRow < 1) {
      setCsvError("Enter a data row number of 1 or greater.");
      return;
    }
    setLoadingCsv(true);
    try {
      const sample = await readCsvSample(csvFile, requestedRow - 1);
      const mapped = mapCsvSample(sample.headers, sample.row);
      setValues(mapped.values);
      setValueKinds(mapped.valueKinds);
      setSampleInfo({ ...mapped, fileName: csvFile.name, rowNumber: sample.rowNumber });
    } catch (loadError) {
      setCsvError(loadError instanceof Error ? loadError.message : "Could not read the selected CSV row.");
    } finally {
      setLoadingCsv(false);
    }
  };

  const submit = async () => {
    setError("");
    const payload = buildPayload(values, valueKinds);
    if (!payload.ok) {
      setError(payload.reason);
      return;
    }
    const eligibility = assessEligibility(values).status;
    setRun(null);
    setSubmitting(true);
    try {
      const { prediction, classId } = await predictSingle(payload.features);
      const next = runFromSingle({
        method: "advanced",
        fileName: sampleInfo?.fileName ?? "advanced-form",
        rowNumber: sampleInfo?.rowNumber ?? 1,
        datasetCategory: sampleInfo ? datasetCategory(sampleInfo.fileName) : "Not identified",
        targetLabel: sampleInfo?.groundTruth && sampleInfo.groundTruth !== "Unknown" ? sampleInfo.groundTruth : null,
        eligibility,
        prediction,
        classId,
      });
      setRun(next);
      onRun(next);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not reach the prediction API.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="ADVANCED TOOLS"
        title="Technical feature form"
        description="The raw 33-feature request used by the saved pipeline, with CSV row import and the exact request contract."
        badge="DIRECT /predict"
      />

      <section className="panel prediction-form-panel">
        <div className="form-panel-header">
          <div>
            <span className="section-kicker">FEATURE INPUT</span>
            <h3>Model feature vector</h3>
          </div>
          <span className="feature-count">{features.length} REQUIRED</span>
        </div>
        <div className="form-advisory">
          <span aria-hidden="true">i</span>
          <p>
            Values are categorical in the saved pipeline. A value outside the saved vocabulary is
            reported with the feature name instead of being replaced by a neighbouring category.
          </p>
        </div>

        <section className="csv-loader" aria-label="Load row from CSV">
          <div className="csv-loader-heading">
            <div>
              <span className="section-kicker">ROW IMPORT</span>
              <h4>Load one row from a CSV</h4>
            </div>
            <span className="csv-stream-note">Reads only through the selected row</span>
          </div>
          <div className="csv-loader-controls">
            <label className="csv-file-control">
              <span>CSV file</span>
              <input
                type="file"
                accept=".csv,text/csv"
                disabled={loadingCsv}
                onChange={(event) => {
                  setCsvFile(event.target.files?.[0] ?? null);
                  setCsvError("");
                  setSampleInfo(null);
                }}
              />
            </label>
            <label className="csv-row-control">
              <span>Data row</span>
              <input
                min="1"
                step="1"
                type="number"
                value={csvRowNumber}
                disabled={loadingCsv}
                onChange={(event) => setCsvRowNumber(event.target.value)}
              />
            </label>
            <button className="button-subtle" disabled={loadingCsv} onClick={() => void loadCsvRow()} type="button">
              {loadingCsv ? "Reading row…" : "Load row"}
            </button>
          </div>
          {csvError && <ErrorNote>{csvError}</ErrorNote>}
          {sampleInfo && (
            <div className="csv-sample-status" role="status">
              <span>
                Loaded <strong>{sampleInfo.fileName}</strong> · data row {sampleInfo.rowNumber}
              </span>
              <span>
                Dataset category: <strong>{datasetCategory(sampleInfo.fileName)}</strong>
              </span>
              {sampleInfo.imputedFeatures.length > 0 && (
                <span className="csv-missing-values">
                  {sampleInfo.imputedFeatures.length} blank cells were mapped to the saved placeholder 0
                  (not observed source values): {sampleInfo.imputedFeatures.join(", ")}.
                </span>
              )}
              {sampleInfo.invalidFeatures.length > 0 && (
                <span className="csv-missing-values">
                  Values that do not fit the saved schema: {sampleInfo.invalidFeatures.join(", ")}.
                </span>
              )}
            </div>
          )}
        </section>

        {groups.map((group) => (
          <div className="feature-group" key={group.title}>
            <div className="feature-group-heading">
              <span>{group.title}</span>
              <i />
            </div>
            <div className="feature-grid">
              {features
                .filter(
                  (feature) =>
                    feature.name.startsWith(group.prefix) &&
                    !(group.exclude && feature.name.startsWith(group.exclude)),
                )
                .map((feature) => (
                  <FeatureField
                    key={feature.name}
                    feature={feature}
                    value={values[feature.name] ?? ""}
                    kind={valueKinds[feature.name]}
                    onValueChange={changeValue}
                    onKindChange={changeKind}
                  />
                ))}
            </div>
          </div>
        ))}

        {error && <ErrorNote>{error}</ErrorNote>}
        <div className="form-footer">
          <span>
            POST <code>/predict</code> · JSON scalars only
          </span>
          <div className="form-actions">
            <button
              className="button-subtle"
              onClick={() => {
                setValues({});
                setValueKinds({});
                setSampleInfo(null);
                setError("");
                setCsvError("");
              }}
              type="button"
            >
              Clear form
            </button>
            <button className="button-primary" disabled={submitting} onClick={() => void submit()} type="button">
              {submitting ? "Classifying…" : "Classify traffic"} <span aria-hidden="true">→</span>
            </button>
          </div>
        </div>
      </section>

      <div className="advanced-aside">
        <section className="panel api-contract">
          <div className="contract-heading">
            <span className="section-kicker">REQUEST CONTRACT</span>
            <span className="method-chip">POST</span>
          </div>
          <code className="contract-path">/predict</code>
          <pre>{`{\n  "features": {\n    "feature_name": value\n  }\n}`}</pre>
          <div className="contract-footer">
            <span>All 33 named features required</span>
            <span>JSON scalar values</span>
          </div>
        </section>
        <section className="panel api-contract">
          <div className="contract-heading">
            <span className="section-kicker">BATCH CONTRACT</span>
            <span className="method-chip">POST</span>
          </div>
          <code className="contract-path">/predict/batch?file_name=…</code>
          <pre>{`Content-Type: text/csv\n\n<raw CSV body>`}</pre>
          <div className="contract-footer">
            <span>Raw text/csv body</span>
            <span>Response adds eligibility fields</span>
          </div>
        </section>
      </div>

      {run && <RunResult run={run} />}
    </div>
  );
}

function FeatureField({
  feature,
  value,
  kind,
  onValueChange,
  onKindChange,
}: {
  feature: ModelFeature;
  value: string;
  kind?: ValueKind;
  onValueChange: (name: string, value: string) => void;
  onKindChange: (name: string, kind: ValueKind) => void;
}) {
  const known = feature.knownValues;
  const options = known?.map((item) => String(item)) ?? null;
  const useSelect = options !== null && options.length <= 20;
  const hint = `${feature.categoryCount} saved ${feature.categoryCount === 1 ? "category" : "categories"}`;

  return (
    <label className="feature-field">
      <span className="feature-name">
        {feature.name}
        <i className={`kind-tag ${feature.inputKind}`}>{feature.inputKind}</i>
      </span>
      <div className="feature-control">
        {useSelect ? (
          <select
            className="feature-value-input"
            value={value}
            onChange={(event) => {
              onValueChange(feature.name, event.target.value);
              if (feature.inputKind === "mixed") {
                const option = known?.find((item) => String(item) === event.target.value);
                onKindChange(feature.name, typeof option === "string" ? "string" : "number");
              }
            }}
          >
            <option value="">—</option>
            {options!.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        ) : (
          <input
            className="feature-value-input"
            type="text"
            placeholder={`e.g. ${feature.examples.slice(0, 2).map(String).join(", ")}`}
            value={value}
            onChange={(event) => onValueChange(feature.name, event.target.value)}
          />
        )}
        {feature.inputKind === "mixed" && (
          <select
            aria-label={`${feature.name} value type`}
            className="kind-select"
            value={kind ?? (typeof known?.[0] === "number" ? "number" : "string")}
            onChange={(event) => onKindChange(feature.name, event.target.value as ValueKind)}
          >
            <option value="number">number</option>
            <option value="string">string</option>
          </select>
        )}
      </div>
      <span className="feature-hint">{hint}</span>
    </label>
  );
}

export function RunResult({ run }: { run: AnalysisRun }) {
  const onDownload = () => downloadRun(run);
  const problems = run.records.filter((record) => record.status === "rejected" || record.status === "error");
  const source =
    run.totalRecords === 1
      ? `row ${formatCount(run.records[0].rowNumber)}`
      : `${formatCount(run.totalRecords)} data rows`;

  return (
    <>
      {/* Names the file and row range this table came from, so a result is never
          attributed to a different file selected in the panel above. */}
      <div className="batch-file-status result-source">
        <span>
          RESULT FOR <strong>{run.fileName}</strong>
        </span>
        <span>{source}</span>
        <span>Processed {new Date(run.createdAt).toLocaleString()}</span>
      </div>

      <VerdictPanel run={run} />

      {run.totalRecords > 1 && (
        <>
          <div className="metric-card-grid batch-summary-grid">
            <MetricCard
              title="Total records"
              value={formatCount(run.totalRecords)}
              subtext="Data rows read from the file"
              accent="blue"
              icon="▦"
            />
            <MetricCard
              title="Classified"
              value={formatCount(run.classified)}
              subtext="Decoded MQTT message present"
              accent="green"
              icon="✓"
            />
            <MetricCard
              title="Not eligible"
              value={formatCount(run.notEligible)}
              subtext="No MQTT classification possible"
              accent="amber"
              icon="◌"
            />
            <MetricCard
              title="Rejected"
              value={formatCount(run.rejected)}
              subtext="Reported with the encoder's reason"
              accent="purple"
              icon="!"
            />
            <MetricCard
              title="Processing errors"
              value={formatCount(run.errors)}
              subtext="Rows that could not be resolved"
              accent="red"
              icon="×"
            />
            <MetricCard
              title="Processing time"
              value={run.processingSeconds === null ? "—" : formatSeconds(run.processingSeconds)}
              subtext={`${formatCount(run.totalRecords)} records`}
              accent="blue"
              icon="◷"
            />
          </div>

          <DistributionChart
            kicker="CLASSIFIED PREDICTIONS"
            title="All six classes"
            bars={runDistribution(run)}
            total={run.classified}
            totalLabel="CLASSIFIED"
          />
        </>
      )}

      <ResultTable run={run} onDownload={onDownload} />

      {problems.length > 0 && (
        <section className="panel batch-rejections">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">REJECTED RECORDS</span>
              <h3>Rows the saved preprocessing refused</h3>
            </div>
            <span className="table-units">{formatCount(run.rejected + run.errors)} REPORTED</span>
          </div>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Row</th>
                  <th>Reason reported by the saved model</th>
                </tr>
              </thead>
              <tbody>
                {problems.map((record) => (
                  <tr key={record.rowNumber}>
                    <td>{formatCount(record.rowNumber)}</td>
                    <td className="batch-reason">{record.explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <p className="result-footnote">
        Processed {new Date(run.createdAt).toLocaleString()} · row numbers refer to data rows in the
        source file, header excluded.
      </p>
    </>
  );
}
