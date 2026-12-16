"""Compare direct saved-pipeline predictions with the running prediction API."""

from __future__ import annotations

import csv
import json
import math
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
DATA_DIR = ROOT / "data" / "Data" / "CSV"
REPORT_PATH = ROOT / "results" / "preprocessing_consistency.csv"
API_URL = "http://127.0.0.1:8000/predict"
DATASETS = (
    "bruteforce.csv",
    "flood.csv",
    "malaria.csv",
    "malformed.csv",
    "slowite.csv",
)
SAMPLE_SIZE = 10
RANDOM_SEED = 7


def json_scalar(value: Any) -> Any:
    """Convert NumPy scalars as the API's JSON request path would."""
    if hasattr(value, "item"):
        value = value.item()
    if value is None or type(value) in (str, int, float, bool):
        if type(value) is float and not math.isfinite(value):
            raise ValueError("Non-finite feature value cannot be represented as JSON")
        return value
    raise TypeError(f"Unsupported JSON feature type: {type(value).__name__}")


def post_prediction(features: dict[str, Any]) -> tuple[str | None, int | None, str]:
    request = urllib.request.Request(
        API_URL,
        data=json.dumps({"features": features}, allow_nan=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        return None, error.code, f"HTTP {error.code}: {detail}"
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return None, None, f"Request failed: {error}"

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as error:
        return None, status, f"Invalid JSON response: {error}"
    prediction = payload.get("prediction") if isinstance(payload, dict) else None
    if not isinstance(prediction, str) or not prediction:
        return None, status, f"Response has no valid prediction field: {payload!r}"
    return prediction, status, ""


def direct_class_name(prediction: Any, id_to_name: dict[int, str]) -> str:
    if hasattr(prediction, "item"):
        prediction = prediction.item()
    if type(prediction) is not int or prediction not in id_to_name:
        raise ValueError(f"Saved pipeline returned unexpected class ID: {prediction!r}")
    return id_to_name[prediction]


def main() -> int:
    if str(MODEL_DIR) not in sys.path:
        sys.path.insert(0, str(MODEL_DIR))
    import joblib

    with (MODEL_DIR / "features.json").open(encoding="utf-8") as file:
        features = json.load(file)
    with (MODEL_DIR / "label_mapping.json").open(encoding="utf-8") as file:
        label_mapping = json.load(file)
    if (
        not isinstance(features, list)
        or len(features) != 33
        or any(not isinstance(name, str) or not name for name in features)
        or len(set(features)) != 33
    ):
        raise ValueError("Saved features.json must contain exactly 33 unique names")
    if not isinstance(label_mapping, dict):
        raise ValueError("Saved label_mapping.json must contain a class mapping")

    pipeline = joblib.load(MODEL_DIR / "frozen_pipeline.joblib")
    if not callable(getattr(pipeline, "predict", None)):
        raise TypeError("Saved frozen pipeline does not provide predict()")
    steps = getattr(pipeline, "named_steps", {})
    preprocess = steps.get("preprocess")
    if preprocess is None or not callable(getattr(preprocess, "transform", None)):
        raise ValueError("Saved pipeline has no usable 'preprocess' transformer")
    if list(getattr(preprocess, "categories", {})) != features:
        raise ValueError("Saved pipeline feature order differs from features.json")
    id_to_name = {value: key for key, value in label_mapping.items()}

    report_rows: list[dict[str, Any]] = []
    for filename in DATASETS:
        path = DATA_DIR / filename
        if not path.is_file():
            report_rows.append({
                "dataset_filename": filename,
                "row_index_zero_based": "",
                "direct_model_prediction": "",
                "api_prediction": "",
                "predictions_match": "",
                "direct_encoded_equals_api_encoded": "",
                "differing_encoded_features": "",
                "http_status": "",
                "api_error": "",
                "error": f"Dataset file not found: {path}",
            })
            continue

        frame = pd.read_csv(path, low_memory=False, encoding="utf-8-sig")
        missing = [name for name in features if name not in frame.columns]
        selected = frame.sample(
            n=min(SAMPLE_SIZE, len(frame)),
            random_state=RANDOM_SEED,
        ) if len(frame) else frame
        if not missing:
            # Training projects ordered feature columns and fills the full
            # source frame before sampling or categorical encoding.
            frame = frame.loc[:, features].fillna(0)
            selected = frame.sample(
                n=min(SAMPLE_SIZE, len(frame)),
                random_state=RANDOM_SEED,
            ) if len(frame) else frame
        for row_index, source_row in selected.iterrows():
            record: dict[str, Any] = {
                "dataset_filename": filename,
                "row_index_zero_based": row_index,
                "direct_model_prediction": "",
                "api_prediction": "",
                "predictions_match": "",
                "direct_encoded_equals_api_encoded": "",
                "differing_encoded_features": "",
                "http_status": "",
                "api_error": "",
                "error": "",
            }
            if missing:
                record["error"] = f"Missing required CSV features: {', '.join(missing)}"
                report_rows.append(record)
                continue

            raw_feature_frame = selected.loc[[row_index], features]
            direct_error = ""
            try:
                direct_encoded = preprocess.transform(raw_feature_frame)
                record["direct_model_prediction"] = direct_class_name(
                    pipeline.predict(raw_feature_frame)[0], id_to_name
                )
            except Exception as error:
                direct_encoded = None
                direct_error = f"Direct inference failed: {type(error).__name__}: {error}"

            try:
                feature_values = {
                    name: json_scalar(raw_feature_frame[name].iloc[0])
                    for name in features
                }
                # Reconstruct the values after a JSON encode/decode, then build
                # the same one-row DataFrame shape used by backend/model.py.
                feature_values = json.loads(json.dumps(
                    feature_values, allow_nan=False
                ))
                api_input_frame = pd.DataFrame([feature_values], columns=features)
            except Exception as error:
                errors = [direct_error] if direct_error else []
                errors.append(f"JSON/API-input preparation failed: {type(error).__name__}: {error}")
                record["api_error"] = errors[-1]
                record["error"] = " | ".join(errors)
                report_rows.append(record)
                continue

            try:
                api_encoded = preprocess.transform(api_input_frame)
                if direct_encoded is not None:
                    same = np.array_equal(direct_encoded, api_encoded)
                    record["direct_encoded_equals_api_encoded"] = same
                    if not same:
                        different = np.flatnonzero(direct_encoded[0] != api_encoded[0])
                        record["differing_encoded_features"] = ", ".join(
                            features[int(index)] for index in different
                        )
            except Exception as error:
                record["error"] = (
                    f"{direct_error} | " if direct_error else ""
                ) + (
                    f"JSON-reconstructed preprocessing failed: "
                    f"{type(error).__name__}: {error}"
                )

            api_prediction, status, api_error = post_prediction(feature_values)
            record["http_status"] = status if status is not None else ""
            if api_prediction is not None:
                record["api_prediction"] = api_prediction
                if record["direct_model_prediction"] != "":
                    record["predictions_match"] = (
                        record["direct_model_prediction"] == api_prediction
                    )
            if api_error:
                record["api_error"] = api_error
            errors = [error for error in (direct_error, api_error) if error]
            if record["error"]:
                errors.append(record["error"])
            record["error"] = " | ".join(dict.fromkeys(errors))
            report_rows.append(record)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "dataset_filename",
        "row_index_zero_based",
        "direct_model_prediction",
        "api_prediction",
        "predictions_match",
        "direct_encoded_equals_api_encoded",
        "differing_encoded_features",
        "http_status",
        "api_error",
        "error",
    ]
    with REPORT_PATH.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(report_rows)

    tested = sum(row["row_index_zero_based"] != "" for row in report_rows)
    matched = sum(row["predictions_match"] is True for row in report_rows)
    mismatched = sum(row["predictions_match"] is False for row in report_rows)
    api_errors = sum(bool(row["api_error"]) for row in report_rows)
    representation_compared = sum(
        isinstance(row["direct_encoded_equals_api_encoded"], (bool, np.bool_))
        for row in report_rows
    )
    representation_equal = sum(
        row["direct_encoded_equals_api_encoded"] is True
        or isinstance(row["direct_encoded_equals_api_encoded"], np.bool_)
        and bool(row["direct_encoded_equals_api_encoded"])
        for row in report_rows
    )

    print(f"Rows tested: {tested}")
    print(f"Matching predictions: {matched}")
    print(f"Mismatching predictions: {mismatched}")
    print(f"API errors: {api_errors}")
    print(
        f"Encoded representations equal: {representation_equal}/{representation_compared}"
    )
    print(f"CSV report: {REPORT_PATH}")
    print("This checks inference-path consistency, not classification accuracy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
