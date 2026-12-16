"""Controlled class-weighted Random Forest comparison against the saved baseline.

The script refuses to train unless all source CSVs match the baseline manifest
and the saved baseline split indices are present and valid.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


ROOT = Path(__file__).resolve().parents[1]
BASELINE_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
DATA_DIR = ROOT / "data" / "Data" / "CSV"
OUTPUT_ROOT = ROOT / "models" / "rf_class_weighted_experiment"
DEPENDENCIES = ("numpy", "pandas", "scikit-learn", "joblib")
BATCH_ROWS = 100_000


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def preflight() -> dict[str, Any]:
    if str(BASELINE_DIR) not in sys.path:
        sys.path.insert(0, str(BASELINE_DIR))
    from preprocessing import CLASSES, FEATURES, SOURCES

    manifest = read_json(BASELINE_DIR / "dataset_manifest.json")
    config = read_json(BASELINE_DIR / "run_config.json")
    saved_features = read_json(BASELINE_DIR / "features.json")
    label_mapping = read_json(BASELINE_DIR / "label_mapping.json")
    if saved_features != FEATURES or len(saved_features) != 33:
        raise ValueError("Saved feature list does not match the baseline preprocessing contract")
    if list(label_mapping) != CLASSES:
        raise ValueError("Saved label mapping order does not match baseline classes")
    if config.get("source_concat_order") != [list(item) for item in SOURCES]:
        raise ValueError("Saved source order differs from baseline preprocessing")
    if config.get("rf_parameters", {}).get("class_weight") is not None:
        raise ValueError("The recorded baseline is not unweighted; refusing to mislabel comparison")

    split_path = BASELINE_DIR / "split_indices.npz"
    if not split_path.is_file():
        raise FileNotFoundError(f"Exact baseline split indices are missing: {split_path}")
    with np.load(split_path) as split:
        if set(split.files) != {"train", "test"}:
            raise ValueError("Saved split_indices.npz must contain train and test arrays")
        train_indices = split["train"].astype(np.int64, copy=True)
        test_indices = split["test"].astype(np.int64, copy=True)
    if len(train_indices) != config["n_train"] or len(test_indices) != config["n_test"]:
        raise ValueError("Saved split index counts do not match run_config.json")

    manifest_by_name = {Path(item["file"]).name: item for item in manifest}
    expected_names = [name for name, _label in SOURCES]
    if list(manifest_by_name) != expected_names:
        raise ValueError("Dataset manifest does not contain sources in baseline concatenation order")

    data_checks = []
    missing = []
    for filename, label in SOURCES:
        record = manifest_by_name[filename]
        path = DATA_DIR / filename
        if record.get("label") != label:
            raise ValueError(f"Manifest label mismatch for {filename}")
        if not path.is_file():
            missing.append(filename)
            data_checks.append({
                "file": filename,
                "label": label,
                "status": "missing",
                "expected_rows": record["rows"],
                "expected_bytes": record["bytes"],
                "expected_sha256": record["sha256"],
            })
            continue
        actual_bytes = path.stat().st_size
        actual_hash = sha256(path)
        if actual_bytes != record["bytes"] or actual_hash != record["sha256"]:
            raise ValueError(
                f"Dataset identity mismatch for {filename}: "
                f"expected {record['sha256']} ({record['bytes']} bytes), "
                f"got {actual_hash} ({actual_bytes} bytes)"
            )
        data_checks.append({
            "file": filename,
            "label": label,
            "status": "verified",
            "rows": record["rows"],
            "bytes": actual_bytes,
            "sha256": actual_hash,
        })

    if missing:
        raise RuntimeError(
            "Exact baseline training is blocked: missing source CSV(s): "
            + ", ".join(missing)
            + ". No alternate split or partial-data training is permitted."
        )

    total_rows = sum(item["rows"] for item in manifest)
    if total_rows != config["n_all"]:
        raise ValueError("Manifest row total does not match baseline run configuration")
    if (
        len(train_indices) + len(test_indices) != total_rows
        or np.any(train_indices < 0)
        or np.any(test_indices < 0)
        or np.any(train_indices >= total_rows)
        or np.any(test_indices >= total_rows)
        or len(np.unique(np.concatenate((train_indices, test_indices)))) != total_rows
    ):
        raise ValueError("Saved train/test indices are not an exact partition of baseline rows")

    preprocessing_artifacts = joblib.load(BASELINE_DIR / "preprocessing.joblib")
    if preprocessing_artifacts.get("features") != saved_features:
        raise ValueError("Saved pipeline category feature order differs from features.json")
    if preprocessing_artifacts.get("classes") != CLASSES:
        raise ValueError("Saved preprocessing classes differ from baseline classes")
    if list(preprocessing_artifacts.get("categories", {})) != saved_features:
        raise ValueError("Saved category vocabulary order differs from features.json")

    return {
        "classes": CLASSES,
        "features": saved_features,
        "sources": SOURCES,
        "manifest": manifest,
        "config": config,
        "label_mapping": label_mapping,
        "train_indices": train_indices,
        "test_indices": test_indices,
        "preprocessing_artifacts": preprocessing_artifacts,
        "data_checks": data_checks,
    }


def encode_source_chunks(
    *,
    sources: list[tuple[str, str]],
    manifest: list[dict[str, Any]],
    features: list[str],
    label_mapping: dict[str, int],
    preprocessing: Any,
    train_indices: np.ndarray,
    test_indices: np.ndarray,
    total_rows: int,
    staging_dir: Path,
) -> tuple[np.memmap, np.memmap, np.ndarray, np.ndarray, dict[str, dict[str, int]]]:
    """Encode CSV chunks directly into disk-backed arrays in saved split order."""
    train_count = len(train_indices)
    test_count = len(test_indices)
    train_path = staging_dir / "train_features.tmp"
    test_path = staging_dir / "test_features.tmp"
    train_matrix = None
    test_matrix = None
    try:
        train_matrix = np.memmap(
            train_path, mode="w+", dtype=np.float32, shape=(train_count, len(features))
        )
        test_matrix = np.memmap(
            test_path, mode="w+", dtype=np.float32, shape=(test_count, len(features))
        )
        train_labels = np.empty(train_count, dtype=np.int8)
        test_labels = np.empty(test_count, dtype=np.int8)

        # Map each source row to its original position in either split array.
        position_lookup = np.full(total_rows, np.iinfo(np.int32).min, dtype=np.int32)
        position_lookup[train_indices] = np.arange(train_count, dtype=np.int32)
        position_lookup[test_indices] = -np.arange(test_count, dtype=np.int32) - 1
        expected_by_name = {Path(item["file"]).name: item for item in manifest}
        offset = 0
        class_supports: dict[str, dict[str, int]] = {}
        for filename, label in sources:
            expected_rows = expected_by_name[filename]["rows"]
            rows_seen = 0
            train_seen = 0
            test_seen = 0
            dtype_map = expected_by_name[filename]["dtypes_before_category_encoding"]
            reader = pd.read_csv(
                DATA_DIR / filename,
                usecols=features,
                dtype={name: dtype_map[name] for name in features},
                low_memory=False,
                chunksize=BATCH_ROWS,
            )
            for chunk in reader:
                chunk = chunk.loc[:, features].fillna(0)
                chunk_rows = len(chunk)
                global_start = offset + rows_seen
                global_stop = global_start + chunk_rows
                positions = position_lookup[global_start:global_stop]
                encoded = preprocessing.transform(chunk)

                train_mask = positions >= 0
                if train_mask.any():
                    train_positions = positions[train_mask]
                    train_matrix[train_positions] = encoded[train_mask]
                    train_labels[train_positions] = label_mapping[label]
                    train_seen += int(train_mask.sum())

                test_mask = positions < 0
                if test_mask.any():
                    test_positions = -positions[test_mask].astype(np.int64) - 1
                    test_matrix[test_positions] = encoded[test_mask]
                    test_labels[test_positions] = label_mapping[label]
                    test_seen += int(test_mask.sum())
                rows_seen += chunk_rows
                del chunk, encoded, positions

            if rows_seen != expected_rows:
                raise ValueError(
                    f"{filename} parsed {rows_seen} rows; manifest expects {expected_rows}"
                )
            class_supports[label] = {"train": train_seen, "test": test_seen}
            offset += rows_seen

        if offset != total_rows:
            raise ValueError(f"Parsed {offset} total rows; expected {total_rows}")
        if sum(item["train"] for item in class_supports.values()) != train_count:
            raise ValueError("Encoded training records do not match saved split size")
        if sum(item["test"] for item in class_supports.values()) != test_count:
            raise ValueError("Encoded test records do not match saved split size")
        train_matrix.flush()
        test_matrix.flush()
        return train_matrix, test_matrix, train_labels, test_labels, class_supports
    except BaseException:
        train_matrix = None
        test_matrix = None
        gc.collect()
        train_path.unlink(missing_ok=True)
        test_path.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate exact baseline inputs and split without creating artifacts or training.",
    )
    args = parser.parse_args()

    try:
        context = preflight()
    except Exception as error:
        print(f"PRE-FLIGHT FAILED: {error}", file=sys.stderr)
        return 2

    print("Pre-flight passed: source hashes, baseline split, and preprocessing verified.")
    train_bytes = len(context["train_indices"]) * len(context["features"]) * np.dtype(np.float32).itemsize
    test_bytes = len(context["test_indices"]) * len(context["features"]) * np.dtype(np.float32).itemsize
    all_bytes = context["config"]["n_all"] * len(context["features"]) * np.dtype(np.float32).itemsize
    print(
        "Encoded-data estimate: "
        f"{train_bytes / (1024 ** 3):.2f} GiB train + "
        f"{test_bytes / (1024 ** 3):.2f} GiB test on disk; "
        f"Random Forest fitting needs at least {train_bytes / (1024 ** 3):.2f} GiB "
        "for the training feature matrix if resident in RAM, plus tree/runtime memory."
    )
    if args.check_only:
        print("Check-only requested; no training or output artifacts were created.")
        return 0

    from preprocessing import CLASSES, SOURCES

    features = context["features"]
    label_mapping = context["label_mapping"]
    train_indices = context["train_indices"]
    test_indices = context["test_indices"]
    total_rows = context["config"]["n_all"]
    parameters = dict(context["config"]["rf_parameters"])
    parameters["class_weight"] = "balanced"
    model = RandomForestClassifier(**parameters)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = OUTPUT_ROOT / f"run_{timestamp}"
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    final_directory: Path | None = None

    with tempfile.TemporaryDirectory(
        prefix=f".staging_{timestamp}_", dir=OUTPUT_ROOT
    ) as temporary_directory:
        staging_dir = Path(temporary_directory)
        train_matrix = None
        test_matrix = None
        try:
            preprocessing = context["preprocessing_artifacts"]
            from preprocessing import FrozenCategoryEncoder

            encoder = FrozenCategoryEncoder(preprocessing["categories"])
            train_matrix, test_matrix, y_train, y_test, class_supports = (
                encode_source_chunks(
                    sources=context["sources"],
                    manifest=context["manifest"],
                    features=features,
                    label_mapping=label_mapping,
                    preprocessing=encoder,
                    train_indices=train_indices,
                    test_indices=test_indices,
                    total_rows=total_rows,
                    staging_dir=staging_dir,
                )
            )
            metadata = {
                "experiment": "class_weight_balanced",
                "baseline_model_dir": str(BASELINE_DIR),
                "source_data_directory": str(DATA_DIR),
                "source_verification": context["data_checks"],
                "features": features,
                "class_order": CLASSES,
                "label_mapping": label_mapping,
                "rf_parameters": parameters,
                "only_model_parameter_changed": "class_weight: null -> balanced",
                "split": {
                    "source": str(BASELINE_DIR / "split_indices.npz"),
                    "train_size": len(train_indices),
                    "test_size": len(test_indices),
                    "seed_from_baseline": context["config"]["seed"],
                    "stratify_from_baseline": context["config"]["stratify"],
                },
                "class_supports": class_supports,
                "dependency_versions": {
                    package: importlib.metadata.version(package) for package in DEPENDENCIES
                },
                "python": sys.version,
                "platform": platform.platform(),
                "memory_and_disk_estimates_bytes": {
                    "encoded_all_rows_disk": all_bytes,
                    "encoded_train_disk": train_bytes,
                    "encoded_test_disk": test_bytes,
                    "random_forest_fit_data_minimum": train_bytes,
                    "note": (
                        "Random Forest trees and sklearn/runtime workspaces require "
                        "additional RAM; their peak is data-dependent."
                    ),
                },
                "training_status": "running",
            }
            (staging_dir / "run_config.json").write_text(
                json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            start = time.perf_counter()
            model.fit(train_matrix, y_train)
            training_seconds = time.perf_counter() - start
            predicted = model.predict(test_matrix)

            y_true_classes = [label_mapping[name] for name in CLASSES]
            report = classification_report(
                y_test,
                predicted,
                labels=y_true_classes,
                target_names=CLASSES,
                output_dict=True,
                zero_division=0,
            )
            confusion = confusion_matrix(y_test, predicted, labels=y_true_classes)
            metrics = {
                "accuracy": accuracy_score(y_test, predicted),
                "macro_f1": f1_score(y_test, predicted, labels=y_true_classes,
                                     average="macro", zero_division=0),
                "balanced_accuracy": balanced_accuracy_score(y_test, predicted),
                "training_seconds": training_seconds,
            }
            pd.DataFrame(report).transpose().to_csv(
                staging_dir / "classification_report.csv", index_label="class_or_average"
            )
            (staging_dir / "classification_report.json").write_text(
                json.dumps(report, indent=2), encoding="utf-8"
            )
            pd.DataFrame(confusion, index=CLASSES, columns=CLASSES).to_csv(
                staging_dir / "confusion_matrix.csv", index_label="actual_class"
            )
            (staging_dir / "metrics.json").write_text(
                json.dumps(metrics, indent=2), encoding="utf-8"
            )
            joblib.dump(model, staging_dir / "random_forest.joblib", compress=3)
            joblib.dump(encoder, staging_dir / "preprocessing.joblib")
            from sklearn.pipeline import Pipeline

            joblib.dump(
                Pipeline([("preprocess", encoder), ("rf", model)]),
                staging_dir / "frozen_pipeline.joblib",
                compress=3,
            )

            baseline_report = pd.read_csv(
                BASELINE_DIR / "classification_report.csv"
            ).set_index("class_or_average")
            comparison: dict[str, Any] = {}
            for class_name in CLASSES:
                comparison[class_name] = {
                    metric: {
                        "baseline": float(baseline_report.loc[class_name, metric]),
                        "class_weighted": float(report[class_name][metric]),
                        "change": float(
                            report[class_name][metric]
                            - baseline_report.loc[class_name, metric]
                        ),
                    }
                    for metric in ("precision", "recall", "f1-score")
                }
            comparison["macro_f1"] = {
                "baseline": float(baseline_report.loc["macro avg", "f1-score"]),
                "class_weighted": float(metrics["macro_f1"]),
                "change": float(
                    metrics["macro_f1"] - baseline_report.loc["macro avg", "f1-score"]
                ),
            }
            baseline_metrics = read_json(BASELINE_DIR / "metrics.json")
            comparison["accuracy"] = {
                "baseline": baseline_metrics["accuracy"],
                "class_weighted": metrics["accuracy"],
                "change": metrics["accuracy"] - baseline_metrics["accuracy"],
            }
            comparison["balanced_accuracy"] = {
                "baseline": baseline_metrics["balanced_accuracy"],
                "class_weighted": metrics["balanced_accuracy"],
                "change": metrics["balanced_accuracy"]
                - baseline_metrics["balanced_accuracy"],
            }
            (staging_dir / "baseline_comparison.json").write_text(
                json.dumps(comparison, indent=2), encoding="utf-8"
            )
            metadata["training_status"] = "complete"
            (staging_dir / "run_config.json").write_text(
                json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            train_matrix = None
            test_matrix = None
            gc.collect()
            (staging_dir / "train_features.tmp").unlink()
            (staging_dir / "test_features.tmp").unlink()
            if output_dir.exists():
                raise FileExistsError(f"Refusing to overwrite experiment run: {output_dir}")
            os.replace(staging_dir, output_dir)
            final_directory = output_dir
        except BaseException:
            if isinstance(train_matrix, np.memmap):
                train_matrix.flush()
            if isinstance(test_matrix, np.memmap):
                test_matrix.flush()
            train_matrix = None
            test_matrix = None
            gc.collect()
            raise

    print(f"Experiment results: {final_directory}")
    print(
        f"Accuracy: {metrics['accuracy']:.6f}; macro F1: {metrics['macro_f1']:.6f}; "
        f"balanced accuracy: {metrics['balanced_accuracy']:.6f}"
    )
    print("Per-class changes: see baseline_comparison.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
