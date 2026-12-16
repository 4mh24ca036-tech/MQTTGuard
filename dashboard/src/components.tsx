/**
 * Shared presentation pieces.
 *
 * Three concepts are always rendered as three separate things, matching the
 * backend: model output, MQTT eligibility, and the user-facing status. A record
 * can therefore show a model prediction and still say "Not eligible" next to it.
 */

import type { ReactNode } from "react";
import { formatCount } from "./batchTools.ts";
import type { DistributionBar } from "./batchTools.ts";
import { classLabel, classTone } from "./catalog.ts";
import { eligibilityLabels, eligibilityTone } from "./eligibility.ts";
import type { EligibilityStatus } from "./eligibility.ts";
import { datasetCategoryCaution } from "./provenance.ts";
import { recordsForTable, statusLabel } from "./records.ts";
import type { AnalysisRun, AnalysisStatus } from "./records.ts";

export function PageIntro({
  kicker,
  title,
  description,
  badge,
}: {
  kicker: string;
  title: string;
  description: string;
  badge: string;
}) {
  return (
    <div className="page-intro">
      <div>
        <span className="section-kicker">{kicker}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <span className="intro-badge">
        <span />
        {badge}
      </span>
    </div>
  );
}

export function MetricCard({
  title,
  value,
  subtext,
  accent,
  icon,
}: {
  title: string;
  value: string;
  subtext: string;
  accent: string;
  icon: string;
}) {
  return (
    <div className="metric-card">
      <div className={`metric-card-icon ${accent}`}>{icon}</div>
      <span className="metric-card-title">{title}</span>
      <strong>{value}</strong>
      <span className="metric-card-subtext">{subtext}</span>
    </div>
  );
}

export function StatusCard({
  title,
  value,
  subtitle,
  icon,
  state,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: string;
  state: string;
}) {
  return (
    <div className="status-card">
      <div className={`status-card-icon ${state}`}>{icon}</div>
      <div className="status-card-label">{title}</div>
      <div className="status-card-value">{value}</div>
      <div className="status-card-subtitle">{subtitle}</div>
    </div>
  );
}

export function MetricMini({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div className="metric-mini">
      <span className={`metric-mini-mark ${tone}`} />
      <span className="metric-mini-label">{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export function DistributionChart({
  kicker,
  title,
  bars,
  total,
  totalLabel,
}: {
  kicker: string;
  title: string;
  bars: DistributionBar[];
  total: number;
  totalLabel: string;
}) {
  const widest = Math.max(1, ...bars.map((bar) => bar.count));
  return (
    <section className="panel batch-chart">
      <div className="panel-heading">
        <div>
          <span className="section-kicker">{kicker}</span>
          <h3>{title}</h3>
        </div>
        <span className="table-units">
          {formatCount(total)} {totalLabel}
        </span>
      </div>
      <div className="batch-bars">
        {bars.map((bar) => (
          <div className="batch-bar-row" key={bar.name}>
            <span className="batch-bar-label">{classLabel(bar.name)}</span>
            <span className="batch-bar-track">
              <i
                className={`batch-bar-fill tone-${classTone(bar.name)}`}
                style={{ width: `${Math.max(bar.count ? 2 : 0, (bar.count / widest) * 100)}%` }}
              />
            </span>
            <span className="batch-bar-value">
              {formatCount(bar.count)}
              <small>{bar.percent.toFixed(1)}%</small>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}

export function EligibilityBadge({ status }: { status: EligibilityStatus }) {
  return (
    <span className={`eligibility-badge tone-${eligibilityTone(status)}`}>
      <i aria-hidden="true" />
      {eligibilityLabels[status]}
    </span>
  );
}

export function StatusPill({ status }: { status: AnalysisStatus }) {
  return <span className={`status-pill status-${status}`}>{statusLabel(status)}</span>;
}

export function ClassChip({ name }: { name: string | null }) {
  if (!name) return <span className="muted-dash">—</span>;
  return <span className={`class-chip tone-${classTone(name)}`}>{classLabel(name)}</span>;
}

/** The two-sentence caution that must accompany any dataset category. */
export function DatasetCaution() {
  return (
    <p className="dataset-caution" role="note">
      <span aria-hidden="true">i</span>
      {datasetCategoryCaution}
    </p>
  );
}

/** Plain-language verdict for one run, with the reconciliation line. */
export function VerdictPanel({ run }: { run: AnalysisRun }) {
  const topPrediction = Object.entries(run.predictionCounts)
    .filter(([, count]) => count > 0)
    .sort((left, right) => right[1] - left[1])[0];
  const reconciled = run.classified + run.notEligible + run.rejected + run.errors === run.totalRecords;

  const headline =
    run.totalRecords === 1
      ? run.classified === 1
        ? "This record carried a decoded MQTT message and was classified."
        : `This record could not support an MQTT classification (${statusLabel(run.records[0].status).toLowerCase()}).`
      : run.classified === 0
        ? "None of the records in this file carried a decoded MQTT message, so no MQTT attack classification was possible."
        : `${formatCount(run.classified)} of ${formatCount(run.totalRecords)} records carried a decoded MQTT message and were classified.`;

  return (
    <section className={`panel verdict-panel ${run.classified ? "positive" : "neutral"}`} aria-live="polite">
      <div className="verdict-head">
        <span className="section-kicker">SUMMARY</span>
        <h3>{headline}</h3>
        {topPrediction && (
          <p>
            Most frequent classification: <strong>{classLabel(topPrediction[0])}</strong>{" "}
            ({formatCount(topPrediction[1])} records).
          </p>
        )}
      </div>
      <div className="verdict-counts">
        <div>
          <strong>{formatCount(run.classified)}</strong>
          <span>Classified</span>
        </div>
        <div>
          <strong>{formatCount(run.notEligible)}</strong>
          <span>Not eligible</span>
        </div>
        <div>
          <strong>{formatCount(run.rejected)}</strong>
          <span>Rejected</span>
        </div>
        <div>
          <strong>{formatCount(run.errors)}</strong>
          <span>Errors</span>
        </div>
        <div>
          <strong>{formatCount(run.totalRecords)}</strong>
          <span>Total records</span>
        </div>
      </div>
      <p className={`verdict-reconciliation ${reconciled ? "" : "broken"}`}>
        {reconciled
          ? `Every record is accounted for exactly once: ${formatCount(run.classified)} classified + ${formatCount(run.notEligible)} not eligible + ${formatCount(run.rejected)} rejected + ${formatCount(run.errors)} errors = ${formatCount(run.totalRecords)}.`
          : `The outcome counts do not add up to ${formatCount(run.totalRecords)} records; treat this run as incomplete.`}
      </p>
    </section>
  );
}

/**
 * The detailed table: one row per record, with the model prediction and the
 * MQTT verdict in separate columns so neither can be mistaken for the other.
 */
export function ResultTable({
  run,
  onDownload,
  limit = 200,
}: {
  run: AnalysisRun;
  onDownload: () => void;
  limit?: number;
}) {
  const rows = recordsForTable(run, limit);
  const hasTargetLabel = run.records.some((record) => record.targetLabel !== null);
  return (
    <section className="panel batch-results">
      <div className="panel-heading">
        <div>
          <span className="section-kicker">PER-RECORD RESULTS</span>
          <h3>Results table</h3>
        </div>
        <button className="button-subtle" onClick={onDownload} type="button">
          Download results CSV
        </button>
      </div>
      {run.labelColumn && (
        <p className="label-column-note">
          Label column detected: <code>{run.labelColumn}</code>. Its values are shown in their own
          column below. They are not used for scoring and are not a verified label for the row.
        </p>
      )}
      <div className="table-scroll">
        <table className="data-table result-table">
          <thead>
            <tr>
              <th>Row number</th>
              <th>Dataset category</th>
              {hasTargetLabel && <th>Target label (from file)</th>}
              <th>MQTT eligibility</th>
              <th>Model prediction</th>
              <th>Status</th>
              <th>Explanation</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((record) => (
              <tr
                key={record.rowNumber}
                className={`status-row-${record.status}`}
                data-status={record.status}
                data-eligibility={record.eligibility}
              >
                <td>{formatCount(record.rowNumber)}</td>
                <td>{record.datasetCategory}</td>
                {hasTargetLabel && <td>{record.targetLabel ?? "—"}</td>}
                <td>
                  <EligibilityBadge status={record.eligibility} />
                </td>
                <td>
                  <ClassChip name={record.prediction} />
                </td>
                <td>
                  <StatusPill status={record.status} />
                </td>
                <td className="result-explanation">{record.explanation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="matrix-footnote">
        Showing {formatCount(rows.length)} of {formatCount(run.records.length)} returned records
        {run.totalRecords > run.records.length &&
          ` (${formatCount(run.totalRecords - run.records.length)} further records are counted but not returned by the API)`}
        {run.records.length > rows.length && " · table capped for readability"}. The download contains
        every returned record with its row number.
      </div>
    </section>
  );
}

export function CautionNote({ children }: { children: ReactNode }) {
  return (
    <div className="form-advisory">
      <span aria-hidden="true">i</span>
      <p>{children}</p>
    </div>
  );
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <div className="form-error" role="alert">
      <span>!</span>
      {children}
    </div>
  );
}
