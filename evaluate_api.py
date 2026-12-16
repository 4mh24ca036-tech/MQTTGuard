"""Evaluate the running MQTTGuard prediction API on a small CSV sample."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
DEFAULT_DATA_DIR = ROOT / "data" / "Data" / "CSV"
DEFAULT_OUTPUT_DIR = ROOT / "results" / "api_evaluation"
DATASETS = (
    ("legitimate_1w.csv", "legitimate"),
    ("slowite.csv", "slowite"),
    ("malaria.csv", "dos"),
    ("malformed.csv", "malformed"),
    ("flood.csv", "flood"),
    ("bruteforce.csv", "bruteforce"),
)
LABELS = ("legitimate", "slowite", "dos", "malformed", "flood", "bruteforce")
ERROR_LABEL = "__api_error__"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate the running API using a reproducible sample of each CSV."
    )
    parser.add_argument("--sample-size", type=int, default=50,
                        help="Maximum number of rows sampled from each dataset (default: 50).")
    parser.add_argument("--seed", type=int, default=7,
                        help="Random sample seed (default: 7).")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000",
                        help="Base URL of the running FastAPI server.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR,
                        help="Directory containing the six CSV dataset files.")
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR,
                        help="Directory containing the existing features.json.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR,
                        help="Parent directory for evaluation result files.")
    return parser.parse_args()


def load_features(model_dir: Path) -> list[str]:
    path = model_dir / "features.json"
    with path.open(encoding="utf-8") as file:
        features = json.load(file)
    if (
        not isinstance(features, list)
        or len(features) != 33
        or any(not isinstance(name, str) or not name for name in features)
        or len(set(features)) != 33
    ):
        raise ValueError(f"{path} must contain exactly 33 unique feature names")
    return features


def to_json_scalar(value: Any) -> Any:
    """Keep CSV scalar types intact while converting NumPy scalars for JSON."""
    if hasattr(value, "item"):
        value = value.item()
    if value is None or type(value) in (str, int, float, bool):
        if type(value) is float and not math.isfinite(value):
            raise ValueError("feature value is not finite")
        return value
    raise ValueError(f"unsupported feature value type: {type(value).__name__}")


def predict(api_url: str, features: dict[str, Any]) -> str:
    url = f"{api_url.rstrip('/')}/predict"
    request = urllib.request.Request(
        url,
        data=json.dumps({"features": features}, allow_nan=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {error.code}: {detail}") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"API request failed: {error}") from error

    try:
        result = json.loads(body)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"API returned invalid JSON: {body[:500]}") from error
    prediction = result.get("prediction") if isinstance(result, dict) else None
    if prediction not in LABELS:
        raise RuntimeError(f"API returned an invalid prediction: {prediction!r}")
    return prediction


def save_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    if args.sample_size < 1:
        print("--sample-size must be at least 1", file=sys.stderr)
        return 2

    try:
        features = load_features(args.model_dir)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Could not load the saved feature list: {error}", file=sys.stderr)
        return 2

    records: list[dict[str, Any]] = []
    dataset_errors: list[dict[str, str]] = []
    sampled_counts: dict[str, int] = {}

    for filename, expected_label in DATASETS:
        path = args.data_dir / filename
        if not path.is_file():
            dataset_errors.append({"dataset": filename, "error": f"File not found: {path}"})
            continue
        try:
            frame = pd.read_csv(path, low_memory=False, encoding="utf-8-sig")
        except Exception as error:
            dataset_errors.append({"dataset": filename, "error": f"Could not read CSV: {error}"})
            continue

        missing_columns = [name for name in features if name not in frame.columns]
        selected = frame.sample(
            n=min(args.sample_size, len(frame)),
            random_state=args.seed,
        ) if len(frame) else frame
        sampled_counts[filename] = len(selected)
        if missing_columns:
            problem = f"CSV is missing required features: {', '.join(missing_columns)}"
            for index in selected.index:
                records.append({
                    "dataset": filename,
                    "row_number": int(index) + 1,
                    "expected_label": expected_label,
                    "prediction": "",
                    "status": "invalid_record",
                    "error": problem,
                })
            continue

        # This is the saved preprocessing pipeline's missing-value behavior.
        selected = selected.loc[:, features].fillna(0)
        for index in selected.index:
            base = {
                "dataset": filename,
                "row_number": int(index) + 1,
                "expected_label": expected_label,
                "prediction": "",
                "status": "",
                "error": "",
            }
            try:
                feature_values = {
                    name: to_json_scalar(selected.at[index, name]) for name in features
                }
                base["prediction"] = predict(args.api_url, feature_values)
                base["status"] = "ok"
            except (TypeError, ValueError) as error:
                base["status"] = "invalid_record"
                base["error"] = str(error)
            except RuntimeError as error:
                base["status"] = "api_error"
                base["error"] = str(error)
            except Exception as error:
                base["status"] = "api_error"
                base["error"] = f"Unexpected evaluation error: {error}"
            records.append(base)

    confusion = {actual: {predicted: 0 for predicted in (*LABELS, ERROR_LABEL)}
                 for actual in LABELS}
    for record in records:
        predicted = record["prediction"] if record["status"] == "ok" else ERROR_LABEL
        if record["expected_label"] in confusion:
            confusion[record["expected_label"]][predicted] += 1

    class_report: dict[str, dict[str, Any]] = {}
    total = len(records)
    correct = 0
    class_f1s: list[float] = []
    recalls_for_balanced_accuracy: list[float] = []
    for label in LABELS:
        true_positive = confusion[label][label]
        support = sum(confusion[label].values())
        predicted_count = sum(confusion[actual][label] for actual in LABELS)
        false_negative = support - true_positive
        precision = true_positive / predicted_count if predicted_count else 0.0
        recall = true_positive / support if support else 0.0
        f1 = (2 * precision * recall / (precision + recall)
              if precision + recall else 0.0)
        class_report[label] = {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "support": support,
        }
        class_f1s.append(f1)
        if support:
            recalls_for_balanced_accuracy.append(recall)
        correct += true_positive

    macro_f1 = sum(class_f1s) / len(class_f1s)
    accuracy = correct / total if total else 0.0
    balanced_accuracy = (
        sum(recalls_for_balanced_accuracy) / len(recalls_for_balanced_accuracy)
        if recalls_for_balanced_accuracy else 0.0
    )
    report = {
        "classes": class_report,
        "accuracy": accuracy,
        "macro_avg": {
            "precision": sum(item["precision"] for item in class_report.values()) / len(LABELS),
            "recall": sum(item["recall"] for item in class_report.values()) / len(LABELS),
            "f1_score": macro_f1,
            "support": total,
        },
        "balanced_accuracy": balanced_accuracy,
        "metric_scope": (
            "All sampled rows. API errors and invalid records count as incorrect "
            "predictions for their expected class."
        ),
    }

    run_dir = args.output_dir / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    save_csv(
        run_dir / "predictions.csv",
        ["dataset", "row_number", "expected_label", "prediction", "status", "error"],
        records,
    )
    save_csv(
        run_dir / "confusion_matrix.csv",
        ["expected_label", *LABELS, ERROR_LABEL],
        [
            {"expected_label": actual, **confusion[actual]}
            for actual in LABELS
        ],
    )
    with (run_dir / "classification_report.json").open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    with (run_dir / "classification_report.txt").open("w", encoding="utf-8") as file:
        file.write("CLASSIFICATION REPORT (sampled API predictions)\n")
        file.write("API errors and invalid records count as incorrect predictions.\n\n")
        file.write(f"{'class':<16}{'precision':>12}{'recall':>12}{'f1-score':>12}{'support':>12}\n")
        for label, metrics in class_report.items():
            file.write(
                f"{label:<16}{metrics['precision']:>12.4f}{metrics['recall']:>12.4f}"
                f"{metrics['f1_score']:>12.4f}{metrics['support']:>12}\n"
            )
        file.write(f"\nAccuracy: {accuracy:.4f}\n")
        file.write(f"Macro F1: {macro_f1:.4f}\n")
        file.write(f"Balanced accuracy: {balanced_accuracy:.4f}\n")
        file.write(f"Sampled rows: {total}\n")
        file.write(f"Successful predictions: {sum(r['status'] == 'ok' for r in records)}\n")
        file.write(f"Invalid records: {sum(r['status'] == 'invalid_record' for r in records)}\n")
        file.write(f"API errors: {sum(r['status'] == 'api_error' for r in records)}\n")
        file.write("\nWARNING: This is a small sample evaluation, not the original held-out "
                   "test-set evaluation. It does not prove real-world attack detection.\n")

    summary = {
        "warning": (
            "This is a small sample evaluation and must not be confused with the original "
            "held-out test-set evaluation. It does not prove real-world attack detection."
        ),
        "sample_size_per_dataset_max": args.sample_size,
        "sampled_counts": sampled_counts,
        "sampled_rows": total,
        "successful_predictions": sum(record["status"] == "ok" for record in records),
        "invalid_records": sum(record["status"] == "invalid_record" for record in records),
        "api_errors": sum(record["status"] == "api_error" for record in records),
        "missing_or_unreadable_datasets": dataset_errors,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "balanced_accuracy": balanced_accuracy,
        "results_directory": str(run_dir),
    }
    with (run_dir / "evaluation_summary.json").open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    print(f"Results: {run_dir}")
    print(f"Rows: {total}; accuracy: {accuracy:.4f}; macro F1: {macro_f1:.4f}; "
          f"balanced accuracy: {balanced_accuracy:.4f}")
    print(f"Invalid records: {summary['invalid_records']}; API errors: {summary['api_errors']}")
    for item in dataset_errors:
        print(f"Dataset issue: {item['dataset']}: {item['error']}", file=sys.stderr)
    print(summary["warning"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
