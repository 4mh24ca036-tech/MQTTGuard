/**
 * Analysis History and Model Performance.
 *
 * History shows the runs produced in this session; performance shows the saved
 * held-out evaluation and the measured difference between recall over all rows
 * and recall over rows that contain a decoded MQTT message.
 */

import { useState } from "react";
import type { ApiSample, Evaluation } from "../api.ts";
import { formatCount, formatSeconds } from "../batchTools.ts";
import { baselineHeadline, categories, eligibilityInsight } from "../catalog.ts";
import { MetricCard, PageIntro } from "../components.tsx";
import { classIds } from "../modelMetadata.ts";
import type { NavigationId } from "../navigation.ts";
import { RunResult } from "./analyse.tsx";
import type { AnalysisMethod, AnalysisRun } from "../records.ts";

const methodLabels: Record<AnalysisMethod, string> = {
  sample: "Sample row",
  upload: "Uploaded file",
  manual: "Guided form",
  advanced: "Advanced form",
};

export function HistoryPage({
  runs,
  onNavigate,
}: {
  runs: AnalysisRun[];
  onNavigate: (section: NavigationId) => void;
}) {
  const [openId, setOpenId] = useState<string | null>(runs[0]?.id ?? null);
  const open = runs.find((run) => run.id === openId) ?? null;

  if (!runs.length) {
    return (
      <div className="page-wrap content-page">
        <PageIntro
          kicker="ANALYSIS HISTORY"
          title="Analysis history"
          description="Every analysis run in this session appears here with its own summary, table and download."
          badge="EMPTY"
        />
        <section className="panel empty-panel">
          <span className="empty-mark" aria-hidden="true">
            ▤
          </span>
          <h3>No analysis yet</h3>
          <p>
            History is held in this browser tab and is cleared when the page is reloaded. Start with a
            sample row to see how the summary and the table fit together.
          </p>
          <button className="button-primary" onClick={() => onNavigate("analyse")} type="button">
            Start an analysis <span aria-hidden="true">→</span>
          </button>
        </section>
      </div>
    );
  }

  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="ANALYSIS HISTORY"
        title="Analysis history"
        description="Runs from this session, newest first. Counts come from the backend accounting, so classified + not eligible + rejected + errors always equals the total."
        badge={`${runs.length} RUN${runs.length === 1 ? "" : "S"}`}
      />
      <div className="history-list">
        {runs.map((run) => (
          <article className={`panel history-card ${run.id === openId ? "selected" : ""}`} key={run.id}>
            <div className="history-row">
              <div className="history-file">
                <span className="section-kicker">{methodLabels[run.method].toUpperCase()}</span>
                <strong>{run.fileName}</strong>
                <span>
                  {new Date(run.createdAt).toLocaleString()} · {run.datasetCategory}
                </span>
              </div>
              <div className="history-counts">
                <span>
                  <b>{formatCount(run.totalRecords)}</b> records
                </span>
                <span>
                  <b>{formatCount(run.classified)}</b> classified
                </span>
                <span>
                  <b>{formatCount(run.notEligible)}</b> not eligible
                </span>
                <span>
                  <b>{formatCount(run.rejected + run.errors)}</b> reported
                </span>
                {run.processingSeconds !== null && <span>{formatSeconds(run.processingSeconds)}</span>}
              </div>
              <button
                className="button-subtle"
                onClick={() => setOpenId(run.id === openId ? null : run.id)}
                type="button"
              >
                {run.id === openId ? "Hide details" : "Show details"}
              </button>
            </div>
          </article>
        ))}
      </div>
      {open && <RunResult run={open} />}
    </div>
  );
}

export function PerformancePage({
  baseline,
  apiSample,
}: {
  baseline: Evaluation | null;
  apiSample: ApiSample | null;
}) {
  const [tab, setTab] = useState<"baseline" | "sample">("baseline");
  const evaluation = tab === "baseline" ? baseline : apiSample;
  const labels = evaluation?.confusion_matrix.labels ?? [];
  const matrix = evaluation?.confusion_matrix.rows ?? [];
  const maxCell = Math.max(1, ...matrix.flat());

  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="MODEL PERFORMANCE"
        title="Model performance"
        description="Saved evaluation artifacts, with the evaluation scope and the packet-eligibility effect kept explicit."
        badge="SOURCE-TRACEABLE"
      />

      <div className="metric-card-grid performance-headline">
        <MetricCard
          title="Accuracy"
          value={`${(baselineHeadline.accuracy * 100).toFixed(2)}%`}
          subtext="All held-out test records"
          accent="green"
          icon="↗"
        />
        <MetricCard
          title="Weighted F1"
          value={baselineHeadline.weightedF1.toFixed(4)}
          subtext="Weighted by class support"
          accent="blue"
          icon="⌁"
        />
        <MetricCard
          title="Macro F1"
          value={baselineHeadline.macroF1.toFixed(4)}
          subtext="Unweighted mean across classes"
          accent="purple"
          icon="◇"
        />
        <MetricCard
          title="Balanced accuracy"
          value={baselineHeadline.balancedAccuracy.toFixed(4)}
          subtext="Mean recall across the six classes"
          accent="amber"
          icon="◉"
        />
      </div>

      <section className="panel imbalance-note">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">WHY ACCURACY AND BALANCED ACCURACY DIVERGE</span>
            <h3>The test split is almost entirely legitimate traffic</h3>
          </div>
          <span className="baseline-tag">{formatCount(baselineHeadline.testRows)} ROWS</span>
        </div>
        <p>
          About {(baselineHeadline.legitimateShare * 100).toFixed(1)}% of the held-out rows are
          legitimate. A model that predicted “legitimate” for every row would already score close to
          that share, so accuracy alone is not evidence that attacks are detected. Balanced accuracy
          and per-class recall are the figures to read.
        </p>
      </section>

      <section className="panel eligibility-explainer">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">ELIGIBILITY EFFECT</span>
            <h3>Recall over all rows and over rows with an MQTT message</h3>
          </div>
        </div>
        <p>{eligibilityInsight.statement}</p>
        <div className="compare-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Class</th>
                <th>Held-out rows</th>
                <th>Without MQTT message</th>
                <th>Recall, all rows</th>
                <th>Recall, MQTT rows</th>
              </tr>
            </thead>
            <tbody>
              {categories.map((row) => (
                <tr key={row.key}>
                  <td>{row.name}</td>
                  <td>{row.testRows === undefined ? "—" : formatCount(row.testRows)}</td>
                  <td>
                    {row.testRows === undefined
                      ? "—"
                      : formatCount(row.testRows - (row.testMqttRows ?? 0))}
                  </td>
                  <td>{(row.recallAll * 100).toFixed(2)}%</td>
                  <td>{row.recallMqtt === undefined ? "—" : `${(row.recallMqtt * 100).toFixed(2)}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="compare-footnote">
          Measured by joining the saved split indices and test predictions with the source rows
          (<code>experiments/submission/eligibility_recall_measurement.py</code>); no retraining and
          no change to the saved pipeline.
        </p>
      </section>

      <div className="evaluation-tabs" role="tablist" aria-label="Evaluation dataset">
        <button
          className={tab === "baseline" ? "selected" : ""}
          onClick={() => setTab("baseline")}
          role="tab"
          aria-selected={tab === "baseline"}
          type="button"
        >
          Original held-out baseline <span>{formatCount(baselineHeadline.testRows)} test rows</span>
        </button>
        <button
          className={tab === "sample" ? "selected" : ""}
          onClick={() => setTab("sample")}
          role="tab"
          aria-selected={tab === "sample"}
          type="button"
        >
          API attack-only sample <span>{apiSample ? formatCount(apiSample.sampled_rows) : "1,000"} rows</span>
        </button>
      </div>

      {!evaluation ? (
        <div className="panel loading-line">Loading saved evaluation results…</div>
      ) : (
        <>
          <section className="evaluation-scope panel">
            <div className="scope-icon">{tab === "baseline" ? "▥" : "◌"}</div>
            <div className="scope-copy">
              <span className="section-kicker">{tab === "baseline" ? "ORIGINAL BASELINE" : "SEPARATE API SAMPLE"}</span>
              <strong>{evaluation.evaluation}</strong>
              <span>
                Source: <code>{evaluation.source}</code>
              </span>
            </div>
            <span className="scope-size">
              {formatCount(tab === "baseline" ? baselineHeadline.testRows : (apiSample?.sampled_rows ?? 1000))}
              <small>{tab === "baseline" ? "HELD-OUT RECORDS" : "ATTACK ROWS ONLY"}</small>
            </span>
          </section>

          {tab === "sample" && (
            <div className="sample-warning" role="note">
              <span>!</span>
              <div>
                <strong>Not comparable to the held-out baseline as a complete evaluation.</strong>
                <p>
                  {apiSample?.warning ??
                    "This is a small sample evaluation and does not prove real-world attack detection."}{" "}
                  The sample has no legitimate-class support.
                </p>
              </div>
            </div>
          )}

          <div className="metric-card-grid">
            <MetricCard
              title="Accuracy"
              value={`${(evaluation.accuracy * 100).toFixed(2)}%`}
              subtext={tab === "baseline" ? "All held-out test records" : "Attack-only sample"}
              accent="green"
              icon="↗"
            />
            <MetricCard
              title="Macro F1"
              value={evaluation.macro_f1.toFixed(4)}
              subtext="Unweighted mean across classes"
              accent="blue"
              icon="⌁"
            />
            <MetricCard
              title="Balanced accuracy"
              value={evaluation.balanced_accuracy.toFixed(4)}
              subtext="Mean recall across supported classes"
              accent="purple"
              icon="◉"
            />
          </div>

          <div className="performance-layout">
            <section className="panel class-metrics-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">PER-CLASS BREAKDOWN</span>
                  <h3>Precision, recall &amp; F1</h3>
                </div>
                <span className="table-units">SCORE · 0—1</span>
              </div>
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Class</th>
                      <th>Precision</th>
                      <th>Recall</th>
                      <th>F1-score</th>
                      <th>Support</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evaluation.classes.map((item) => (
                      <tr key={item.name} className={item.support === 0 ? "unsupported-row" : ""}>
                        <td>
                          <span
                            className={`table-class-dot tone-${
                              categories.find((category) => category.key === item.name)?.tone ?? "blue"
                            }`}
                          />
                          {categories.find((category) => category.key === item.name)?.name ?? item.name}
                        </td>
                        <td>{item.support ? item.precision.toFixed(4) : "—"}</td>
                        <td>{item.support ? item.recall.toFixed(4) : "—"}</td>
                        <td>{item.support ? item.f1.toFixed(4) : "—"}</td>
                        <td>{formatCount(item.support)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {tab === "sample" && (
                <div className="unsupported-footnote">
                  Legitimate is shown with no score because this sample contained zero legitimate test
                  rows; the zero-support row is not a measured class result.
                </div>
              )}
            </section>

            <section className="panel confusion-panel">
              <div className="panel-heading">
                <div>
                  <span className="section-kicker">ERROR DISTRIBUTION</span>
                  <h3>Confusion matrix</h3>
                </div>
                <span className="matrix-key">
                  <i /> More records
                </span>
              </div>
              <div className="matrix-scroll">
                <table className="confusion-table">
                  <thead>
                    <tr>
                      <th>
                        Actual ↓<br />
                        Predicted →
                      </th>
                      {labels.map((label) => (
                        <th key={label}>
                          {categories.find((category) => category.key === label)?.name ?? label}
                          <small> · class {classIds[label]}</small>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {matrix.map((row, rowIndex) => (
                      <tr key={labels[rowIndex]}>
                        <th>{categories.find((category) => category.key === labels[rowIndex])?.name ?? labels[rowIndex]}</th>
                        {row.map((count, columnIndex) => {
                          const alpha = count ? 0.08 + 0.56 * (count / maxCell) : 0;
                          return (
                            <td
                              key={`${rowIndex}-${columnIndex}`}
                              style={{ backgroundColor: count ? `rgba(44, 197, 149, ${alpha})` : undefined }}
                            >
                              {formatCount(count)}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="matrix-footnote">Rows are actual classes. Columns are predicted classes.</div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
