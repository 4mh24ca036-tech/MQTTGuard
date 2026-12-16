/**
 * Overview, Attack Categories and About.
 *
 * These three pages explain the same model from different angles: what the tool
 * does, what each class in the dataset represents, and what the tool honestly
 * cannot determine.
 */

import type { ReactNode } from "react";
import type { ApiSample, Evaluation, Health } from "../api.ts";
import { baselineHeadline, categories, eligibilityInsight } from "../catalog.ts";
import { DatasetCaution, MetricMini, PageIntro, StatusCard } from "../components.tsx";
import { datasetSources } from "../provenance.ts";
import { classIds } from "../modelMetadata.ts";
import type { NavigationId } from "../navigation.ts";
import { formatCount } from "../batchTools.ts";

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(2)}%`;
}

export function OverviewPage({
  health,
  baseline,
  apiSample,
  runCount,
  onNavigate,
}: {
  health: Health;
  baseline: Evaluation | null;
  apiSample: ApiSample | null;
  runCount: number;
  onNavigate: (section: NavigationId) => void;
}) {
  return (
    <div className="page-wrap">
      <section className="hero-panel">
        <div className="hero-grid">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="eyebrow-line" /> MQTT TRAFFIC ANALYSIS{" "}
              <span className="eyebrow-separator">/</span> SAVED MODEL
            </div>
            <h1>
              MQTTGuard —<br />
              <span>Network Traffic Security Analysis</span>
            </h1>
            <p>
              Analyze network traffic and identify patterns that may indicate suspicious MQTT
              activity.
            </p>
            <div className="hero-actions">
              <button className="button-primary" onClick={() => onNavigate("analyse")} type="button">
                Start an analysis <span aria-hidden="true">→</span>
              </button>
              <button className="button-subtle" onClick={() => onNavigate("performance")} type="button">
                View model performance
              </button>
            </div>
            <div className="hero-meta">
              <span className="live-beacon" /> LIVE API STATUS <span className="meta-divider" /> Auto-check
              every 15 sec
            </div>
          </div>
          <div className="network-visual" aria-label="Abstract network traffic visualization">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="visual-orbit orbit-three" />
            <div className="visual-grid" />
            <svg className="visual-lines" viewBox="0 0 420 340" aria-hidden="true">
              <path d="M62 205 151 110 226 165 330 78M151 110l-27 137 102-82 30 117 74-204M62 205l62 42 100-82 104 37" />
              <circle cx="62" cy="205" r="5" />
              <circle cx="151" cy="110" r="5" />
              <circle cx="226" cy="165" r="7" />
              <circle cx="330" cy="78" r="5" />
              <circle cx="124" cy="247" r="4" />
              <circle cx="256" cy="282" r="5" />
              <circle cx="330" cy="214" r="5" />
            </svg>
            <div className="visual-center">
              <div className="center-ring" />
              <div className="center-shield">
                <svg viewBox="0 0 48 54" aria-hidden="true">
                  <path d="M24 3 42 10v14c0 12-7.6 21.3-18 27C13.6 45.3 6 36 6 24V10L24 3Z" />
                  <path d="m15 26 6 6 13-14" />
                </svg>
              </div>
            </div>
            <div className="visual-label label-top">
              <span />{" "}
              <b>
                {health.connected
                  ? health.modelLoaded
                    ? "PREDICTION API CONNECTED"
                    : "MODEL UNAVAILABLE"
                  : "PREDICTION API DISCONNECTED"}
              </b>
            </div>
            <div className="visual-label label-bottom">
              RF CLASSIFIER <b>33 FEATURES</b>
            </div>
            <div className="visual-coordinate">
              41°24'12.2"N
              <br />
              02°10'26.5"E
            </div>
          </div>
        </div>
      </section>

      <div className="section-heading overview-heading">
        <div>
          <span className="section-kicker">HOW A RESULT IS PRODUCED</span>
          <h2>Three separate answers</h2>
        </div>
        <span className="muted-timestamp">
          {health.checkedAt ? `Checked ${health.checkedAt.toLocaleTimeString()}` : "Checking backend…"}
        </span>
      </div>

      <div className="step-grid">
        <article className="panel step-card">
          <span className="step-index">01</span>
          <h3>Packet eligibility</h3>
          <p>
            The row is checked against the capture fields. A segment with no TCP payload, or with
            payload but no decoded MQTT message, cannot support an MQTT-specific verdict.
          </p>
        </article>
        <article className="panel step-card">
          <span className="step-index">02</span>
          <h3>Model output</h3>
          <p>
            The saved Random Forest pipeline always returns one of six classes. Its output is kept
            available for technical review, even when the row is not eligible.
          </p>
        </article>
        <article className="panel step-card">
          <span className="step-index">03</span>
          <h3>Interpretation</h3>
          <p>
            Only a row with a decoded MQTT message is reported as an MQTT classification. Every
            other row is reported with the reason instead of being dropped or silently relabelled.
          </p>
        </article>
      </div>

      <div className="overview-grid">
        <StatusCard
          title="Backend connection"
          value={health.connected ? "Connected" : "Offline"}
          subtitle={health.error ?? "FastAPI · 127.0.0.1:8000"}
          icon="↔"
          state={health.connected ? "good" : "bad"}
        />
        <StatusCard
          title="Model availability"
          value={health.modelLoaded ? "Loaded" : health.connected ? "Unavailable" : "Unknown"}
          subtitle={
            health.modelLoaded
              ? "Saved Random Forest pipeline"
              : health.connected
                ? "Check model artifacts"
                : "Waiting for health check"
          }
          icon="◈"
          state={health.modelLoaded ? "good" : "neutral"}
        />
        <StatusCard
          title="Input features"
          value="33"
          subtitle="Named model features · ordered schema"
          icon="▦"
          state="blue"
        />
        <StatusCard
          title="Analyses this session"
          value={String(runCount).padStart(2, "0")}
          subtitle={runCount ? "Open Analysis History" : "No analysis run yet"}
          icon="▤"
          state="blue"
        />
      </div>

      <div className="overview-lower">
        <section className="panel class-overview">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">CLASSIFICATION SCOPE</span>
              <h3>Supported traffic classes</h3>
            </div>
            <button className="text-link" onClick={() => onNavigate("categories")} type="button">
              View all <span>→</span>
            </button>
          </div>
          <div className="class-list">
            {categories.map((item) => (
              <div className="class-list-row" key={item.key}>
                <span className={`class-index tone-${item.tone}`}>
                  {String(classIds[item.key]).padStart(2, "0")}
                </span>
                <span className={`class-dot tone-${item.tone}`} />
                <strong>{item.name}</strong>
                <span className="class-key">{item.summary}</span>
                <span className="class-arrow">↗</span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel performance-glance">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">SAVED HELD-OUT EVALUATION</span>
              <h3>Baseline snapshot</h3>
            </div>
            <span className="baseline-tag">BASELINE</span>
          </div>
          {baseline ? (
            <>
              <div className="glance-metrics">
                <MetricMini label="Accuracy" value={formatPercent(baseline.accuracy)} tone="green" />
                <MetricMini label="Macro F1" value={baseline.macro_f1.toFixed(3)} tone="blue" />
                <MetricMini label="Balanced accuracy" value={baseline.balanced_accuracy.toFixed(3)} tone="purple" />
              </div>
              <div className="baseline-note">
                <span className="note-icon">i</span>
                <span>
                  {formatCount(baselineHeadline.testRows)} held-out rows · not the API sample
                </span>
              </div>
              {apiSample && (
                <div className="sample-strip">
                  <span>Separate API sample</span>
                  <strong>{formatCount(apiSample.sampled_rows)} attack rows</strong>
                  <span>· no legitimate-class rows</span>
                </div>
              )}
            </>
          ) : (
            <div className="loading-line">Loading saved evaluation data…</div>
          )}
        </section>
      </div>
    </div>
  );
}

export function CategoriesPage() {
  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="CLASS CATALOGUE"
        title="Attack categories"
        description="The saved classifier returns one of six labels. These names describe the source datasets used to train it, not a complete taxonomy of MQTT threats."
        badge="6 CLASSES"
      />
      <DatasetCaution />
      <div className="category-cards">
        {categories.map((item) => {
          const source = datasetSources.find((entry) => entry.category === item.key);
          return (
            <article className="panel category-card" key={item.key}>
              <div className="category-card-top">
                <span className={`category-symbol tone-${item.tone}`}>
                  {item.key === "legitimate" ? "✓" : "!"}
                </span>
                <span className="category-index">CLASS {classIds[item.key]}</span>
              </div>
              <h3>{item.name}</h3>
              <span className={`category-key tone-${item.tone}`}>{item.summary}</span>
              <p>{item.whatItMeans}</p>
              <div className="category-card-rule" />
              <dl className="category-facts">
                <div>
                  <dt>Recall, all held-out rows</dt>
                  <dd>{formatPercent(item.recallAll)}</dd>
                </div>
                {item.recallMqtt !== undefined && (
                  <div>
                    <dt>Recall, rows with a decoded MQTT message</dt>
                    <dd className="highlight">
                      {formatPercent(item.recallMqtt)}{" "}
                      <small>
                        ({formatCount(item.testMqttRows ?? 0)} of {formatCount(item.testRows ?? 0)} test rows)
                      </small>
                    </dd>
                  </div>
                )}
                <div>
                  <dt>Source dataset</dt>
                  <dd>
                    <code>{source?.fileName ?? "—"}</code>
                    {source && <small> · {formatCount(source.rows)} rows</small>}
                  </dd>
                </div>
              </dl>
              <div className="category-card-footer">
                <span>MODEL OUTPUT LABEL</span>
                <code>{item.key}</code>
              </div>
            </article>
          );
        })}
      </div>

      <section className="panel eligibility-explainer">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">WHY TWO RECALL FIGURES</span>
            <h3>Most missed attack rows contain no MQTT message</h3>
          </div>
        </div>
        <p>{eligibilityInsight.statement}</p>
        <div className="compare-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Class</th>
                <th>Held-out rows</th>
                <th>Rows with no MQTT message</th>
                <th>Recall, all rows</th>
                <th>Recall, MQTT rows</th>
              </tr>
            </thead>
            <tbody>
              {eligibilityInsight.rows.map((row) => (
                <tr key={row.key}>
                  <td>{row.name}</td>
                  <td>{formatCount(row.testRows ?? 0)}</td>
                  <td>{formatCount((row.testRows ?? 0) - (row.testMqttRows ?? 0))}</td>
                  <td>{formatPercent(row.recallAll)}</td>
                  <td>{formatPercent(row.recallMqtt ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="compare-footnote">
          Measured on the saved held-out split, joined with the same row numbers the baseline
          evaluation used by <code>experiments/submission/eligibility_recall_measurement.py</code>.
          Nothing was retrained or re-tuned for this table.
        </p>
      </section>

      <div className="taxonomy-note panel">
        <span className="note-icon">i</span>
        <p>
          A predicted class is a model classification from supplied feature values. It is not a
          severity score, confidence estimate, or automated incident verdict.
        </p>
      </div>
    </div>
  );
}

export function AboutPage({ onNavigate }: { onNavigate: (section: NavigationId) => void }) {
  return (
    <div className="page-wrap content-page">
      <PageIntro
        kicker="PROJECT NOTES"
        title="About MQTTGuard"
        description="What this tool can determine, what it cannot, and how the numbers in it were measured."
        badge="RESEARCH PROTOTYPE"
      />
      <section className="about-banner panel">
        <div className="about-emblem">
          M<span>G</span>
        </div>
        <div>
          <span className="section-kicker">MQTTGUARD · ML-BASED ANOMALY CLASSIFICATION</span>
          <h3>A research prototype for inspecting MQTT traffic patterns.</h3>
          <p>
            The dashboard sends feature rows to the existing FastAPI service, which uses the saved
            Random Forest pipeline. It does not capture packets, decode live traffic, or monitor a
            broker. Everything it reports comes from the feature values it is given.
          </p>
        </div>
      </section>

      <div className="about-columns">
        <section className="panel about-block">
          <span className="section-kicker">WHAT IT CAN DETERMINE</span>
          <h3>Model output for an MQTT feature row</h3>
          <ul className="plain-list">
            <li>One of six dataset classes for any row whose 33 features the saved pipeline accepts.</li>
            <li>Whether that row contains a decoded MQTT message, and therefore whether the class is reported as an MQTT classification.</li>
            <li>Which rows were rejected by the frozen preprocessing, with the row number and the exact reason.</li>
            <li>The dataset category of a file, when the file name matches a documented dataset file.</li>
          </ul>
        </section>
        <section className="panel about-block">
          <span className="section-kicker">WHAT IT CANNOT DETERMINE</span>
          <h3>No live capture, no per-row ground truth</h3>
          <ul className="plain-list">
            <li>It does not capture traffic or read PCAP files; a CSV of extracted features is required.</li>
            <li>A dataset category is not an independently verified label for an individual row.</li>
            <li>A prediction is not proof that traffic is safe or malicious, and it carries no confidence score.</li>
            <li>Rows without a decoded MQTT message are reported as not eligible, not as an attack.</li>
          </ul>
        </section>
      </div>

      <div className="limitations-grid">
        <Limitation icon="◫" title="Class imbalance" tone="amber">
          The training set is 98.6% legitimate traffic. Overall accuracy can look high while minority
          attack classes have much lower recall and F1.
        </Limitation>
        <Limitation icon="!" title="False negatives are possible" tone="red">
          Some attacks are classified as legitimate traffic. Most missed attack rows in the held-out
          split are packets with no MQTT message at all.
        </Limitation>
        <Limitation icon="⌁" title="Feature quality matters" tone="blue">
          Inputs must come from the expected MQTT feature extraction process. The frozen categorical
          encoder rejects values outside its learned vocabulary.
        </Limitation>
        <Limitation icon="▥" title="Evaluation scopes differ" tone="purple">
          Baseline metrics use the saved held-out split. The separate 1,000-row API evaluation samples
          five attack datasets and contains no legitimate rows.
        </Limitation>
      </div>

      <section className="panel about-block run-instructions">
        <span className="section-kicker">RUNNING IT LOCALLY</span>
        <h3>Two processes</h3>
        <ol className="plain-list">
          <li>
            Backend: <code>.venv\Scripts\python -m uvicorn backend.main:app --port 8000</code> from the
            repository root. <code>/health</code> should report <code>model_loaded: true</code>.
          </li>
          <li>
            Frontend: <code>npm run dev</code> in <code>dashboard/</code>, then open{" "}
            <code>http://127.0.0.1:5173</code>. The Vite proxy forwards <code>/health</code> and{" "}
            <code>/predict</code> to port 8000.
          </li>
          <li>
            Shortest demonstration: <button className="text-link inline" onClick={() => onNavigate("analyse")} type="button">Start Analysis → Try a sample</button>, which sends real rows
            from the class CSVs without needing a file upload.
          </li>
        </ol>
      </section>

      <div className="research-caveat">
        <span>!</span>
        <p>
          <strong>Not a production security control.</strong> Validate the system on
          deployment-specific, independently collected data and retain human review and other security
          controls.
        </p>
      </div>
    </div>
  );
}

function Limitation({
  icon,
  title,
  tone,
  children,
}: {
  icon: string;
  title: string;
  tone: string;
  children: ReactNode;
}) {
  return (
    <article className="panel limitation-card">
      <span className={`limitation-icon ${tone}`}>{icon}</span>
      <h3>{title}</h3>
      <p>{children}</p>
    </article>
  );
}

