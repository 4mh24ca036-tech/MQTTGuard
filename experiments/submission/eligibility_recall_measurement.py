"""Recompute the eligibility / recall table quoted in the frontend and the report.

The dashboard shows two numbers per class: the saved held-out recall over every
row of the class, and the recall over the rows that actually carry a decoded
MQTT message. The second number is the reason the tool separates "model output"
from "MQTT eligibility", so it has to be reproducible.

Two measurements are printed, because they answer different questions:

``test30_reduced``
    The 99,290-row reduced held-out sample, run through the same code path as
    ``/predict/batch``: classification, eligibility and rejection are measured
    end to end, so the table doubles as a batch-accounting check.

``held-out split``
    The saved ``test_predictions.npz`` (3,624,354 rows) joined back to the class
    CSVs through ``raw_row_index`` and ``dataset_manifest.json``. The saved
    predictions are reused, never recomputed, so this table is the one the
    dashboard quotes for the official split. The 3.15 GB legitimate CSV is
    skipped; every attack class is included.

It never fits, retrains, reorders or rewrites the saved model. Run it from the
repository root:

    .venv\\Scripts\\python.exe experiments\\submission\\eligibility_recall_measurement.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.batch import analyse_csv  # noqa: E402
from backend.eligibility import STATUSES, assess_frame  # noqa: E402
from backend.model import MODEL_DIR, load_artifacts  # noqa: E402

DATASET = ROOT / "data" / "Data" / "FINAL_CSV" / "test30_reduced.csv"
PREDICTIONS = MODEL_DIR / "test_predictions.npz"
MANIFEST = MODEL_DIR / "dataset_manifest.json"
SOURCE_DIR = ROOT / "data" / "Data" / "CSV"
REPORT = Path(__file__).with_name("eligibility_recall_measurement.json")

CLASS_ORDER = ("legitimate", "bruteforce", "dos", "flood", "malformed", "slowite")


def measure_reduced_sample(artifacts) -> dict:
    """Classify the reduced held-out sample end to end and split the recall."""
    text = DATASET.read_text(encoding="utf-8")

    summary = analyse_csv(
        text,
        artifacts,
        file_name=DATASET.name,
        max_result_rows=1_000_000,
        max_rejected_rows=1_000_000,
    )

    print(f"file              : {DATASET.name}")
    print(f"rows              : {summary.total_records}")
    print(f"label column      : {summary.label_column}")
    print(f"classified        : {summary.classified_records}")
    print(f"not eligible      : {summary.not_eligible_records}")
    print(f"rejected          : {summary.rejected_records}")
    print(f"errors            : {summary.error_records}")
    print(
        "reconciliation    : "
        f"{summary.classified_records} + {summary.not_eligible_records} + "
        f"{summary.rejected_records} + {summary.error_records} = "
        f"{summary.total_records}"
    )
    print(f"eligibility       : {summary.eligibility_counts}")
    print(f"normalised values : {summary.normalised_values}")
    print(f"seconds           : {summary.processing_seconds}")

    rows = Counter()
    eligible_rows = Counter()
    correct_all = Counter()
    correct_eligible = Counter()
    eligibility_by_class: dict[str, Counter] = defaultdict(Counter)

    for record in summary.records:
        truth = record.dataset_label
        if truth is None:
            continue
        rows[truth] += 1
        eligibility_by_class[truth][record.eligibility] += 1
        if record.eligibility == "mqtt":
            eligible_rows[truth] += 1
        if record.prediction is not None:
            if record.prediction == truth:
                correct_all[truth] += 1
                if record.eligibility == "mqtt":
                    correct_eligible[truth] += 1

    table: dict[str, dict[str, float | int]] = {}
    print("\n| class | rows | mqtt rows | recall (all rows) | recall (mqtt rows) |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for name in CLASS_ORDER:
        total = rows[name]
        mqtt_rows = eligible_rows[name]
        recall_all = correct_all[name] / total if total else 0.0
        recall_mqtt = correct_eligible[name] / mqtt_rows if mqtt_rows else 0.0
        table[name] = {
            "rows": total,
            "mqtt_rows": mqtt_rows,
            "correct_all": correct_all[name],
            "correct_mqtt": correct_eligible[name],
            "recall_all": round(recall_all, 4),
            "recall_mqtt": round(recall_mqtt, 4),
            "eligibility": {status: eligibility_by_class[name][status] for status in STATUSES},
        }
        print(
            f"| {name} | {total} | {mqtt_rows} | {recall_all:.4f} | {recall_mqtt:.4f} |"
        )

    total_rows = sum(rows.values())
    total_correct = sum(correct_all.values())
    mqtt_total = sum(eligible_rows.values())
    mqtt_correct = sum(correct_eligible.values())
    print(f"\noverall rows        : {total_rows}")
    print(f"overall correct     : {total_correct} ({total_correct / total_rows:.4f})")
    print(f"mqtt rows           : {mqtt_total}")
    print(f"mqtt correct        : {mqtt_correct} ({mqtt_correct / mqtt_total:.4f})")

    return {
        "dataset": DATASET.name,
        "total_records": summary.total_records,
        "classified_records": summary.classified_records,
        "not_eligible_records": summary.not_eligible_records,
        "rejected_records": summary.rejected_records,
        "error_records": summary.error_records,
        "eligibility_counts": summary.eligibility_counts,
        "normalised_values": summary.normalised_values,
        "overall": {
            "rows": total_rows,
            "correct": total_correct,
            "recall": round(total_correct / total_rows, 4),
            "mqtt_rows": mqtt_total,
            "mqtt_correct": mqtt_correct,
            "mqtt_recall": round(mqtt_correct / mqtt_total, 4),
        },
        "classes": table,
    }


def measure_held_out_split() -> dict:
    """Join the saved test predictions back to the class CSVs and split the recall."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    label_mapping = json.loads((MODEL_DIR / "label_mapping.json").read_text(encoding="utf-8"))
    names = {value: key for key, value in label_mapping.items()}
    saved = np.load(PREDICTIONS)
    raw_index = saved["raw_row_index"]
    y_true = saved["y_true"]
    y_pred = saved["y_pred"]

    table: dict[str, dict[str, float | int]] = {}
    print("\nheld-out split from test_predictions.npz")
    print("| class | held-out rows | mqtt rows | recall (all rows) | recall (mqtt rows) |")
    print("| --- | ---: | ---: | ---: | ---: |")
    printed = 0
    for entry in manifest:
        label = entry["label"]
        if label == "legitimate":
            continue  # 3.15 GB source file; see the report for the reason it is skipped
        offset = entry["source_row_offset"]
        mask = (raw_index >= offset) & (raw_index < offset + entry["rows"])
        if not mask.any():
            continue
        positions = raw_index[mask] - offset
        source = SOURCE_DIR / Path(entry["file"]).name
        frame = pd.read_csv(
            source, usecols=["tcp.len", "mqtt.msgtype"], dtype=str, low_memory=False
        )
        eligibilities = assess_frame(frame.iloc[positions].reset_index(drop=True))
        is_mqtt = np.array([item.status == "mqtt" for item in eligibilities])
        truth = np.array([names[int(value)] for value in y_true[mask]])
        predicted = np.array([names[int(value)] for value in y_pred[mask]])
        correct = predicted == truth
        total = int(mask.sum())
        mqtt_rows = int(is_mqtt.sum())
        recall_all = correct.mean()
        recall_mqtt = correct[is_mqtt].mean() if mqtt_rows else 0.0
        table[label] = {
            "rows": total,
            "mqtt_rows": mqtt_rows,
            "correct_all": int(correct.sum()),
            "correct_mqtt": int(correct[is_mqtt].sum()),
            "recall_all": round(float(recall_all), 4),
            "recall_mqtt": round(float(recall_mqtt), 4),
        }
        print(f"| {label} | {total} | {mqtt_rows} | {recall_all:.4f} | {recall_mqtt:.4f} |")
        printed += total

    print(f"\nattack rows joined : {printed}")
    return {
        "predictions": PREDICTIONS.name,
        "manifest": MANIFEST.name,
        "skipped_classes": ["legitimate"],
        "classes": table,
    }


def measure_class_files(artifacts) -> dict:
    """Account for every row of each original class file, one bucket per row."""
    table: dict[str, dict[str, object]] = {}
    print("\noriginal class files (legitimate_1w.csv is 3.15 GB and is not re-read here)")
    print("| file | rows | classified | not eligible | rejected | no payload | payload, no MQTT |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in ("bruteforce.csv", "flood.csv", "malaria.csv", "malformed.csv", "slowite.csv"):
        source = SOURCE_DIR / name
        summary = analyse_csv(
            source.read_text(encoding="utf-8"),
            artifacts,
            file_name=name,
            max_result_rows=0,
            max_rejected_rows=100_000,
        )
        eligibility = summary.eligibility_counts
        table[name] = {
            "total_records": summary.total_records,
            "classified_records": summary.classified_records,
            "not_eligible_records": summary.not_eligible_records,
            "rejected_records": summary.rejected_records,
            "error_records": summary.error_records,
            "eligibility_counts": eligibility,
            "prediction_counts": summary.prediction_counts,
            "ineligible_prediction_counts": summary.ineligible_prediction_counts,
            "label_column": summary.label_column,
            "seconds": summary.processing_seconds,
        }
        print(
            f"| {name} | {summary.total_records} | {summary.classified_records} | "
            f"{summary.not_eligible_records} | {summary.rejected_records} | "
            f"{eligibility['no_payload']} | {eligibility['payload_without_mqtt']} |"
        )
    return table


def main() -> int:
    artifacts = load_artifacts()
    payload = {
        "reduced_sample": measure_reduced_sample(artifacts),
        "held_out_split": measure_held_out_split(),
        "class_files": measure_class_files(artifacts),
    }
    REPORT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"\nwritten            : {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
