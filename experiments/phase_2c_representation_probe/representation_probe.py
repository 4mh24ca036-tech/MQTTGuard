"""Isolated diagnostic for representation compatibility with the frozen encoder.

This module never calls the prediction API and never writes outside its
experiment directory. Empty fields and unknown payloads remain unchanged.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_DIR = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
TEST_A = ROOT / "results" / "filter_compatibility_20261108" / "test_a_mqtt_only.csv"
TEST_B = ROOT / "results" / "filter_compatibility_20261108" / "test_b_tcp_port.csv"

HEX_FEATURES = {
    "tcp.flags",
    "mqtt.conack.flags",
    "mqtt.conflags",
    "mqtt.hdrflags",
}
BOOLEAN_FEATURES = {
    "mqtt.conack.flags.reserved",
    "mqtt.conack.flags.sp",
    "mqtt.conflag.cleansess",
    "mqtt.conflag.passwd",
    "mqtt.conflag.reserved",
    "mqtt.conflag.retain",
    "mqtt.conflag.uname",
    "mqtt.conflag.willflag",
    "mqtt.dupflag",
    "mqtt.retain",
}
NUMERIC_FEATURES = {
    "tcp.len",
    "mqtt.conack.val",
    "mqtt.conflag.qos",
    "mqtt.kalive",
    "mqtt.len",
    "mqtt.msgid",
    "mqtt.msgtype",
    "mqtt.proto_len",
    "mqtt.qos",
    "mqtt.ver",
    "mqtt.sub.qos",
    "mqtt.suback.qos",
    "mqtt.willmsg_len",
    "mqtt.willtopic_len",
    "tcp.time_delta",
}
MQTT_FIELDS = {
    feature
    for feature in (
        "mqtt.conack.flags",
        "mqtt.conack.flags.reserved",
        "mqtt.conack.flags.sp",
        "mqtt.conack.val",
        "mqtt.conflag.cleansess",
        "mqtt.conflag.passwd",
        "mqtt.conflag.qos",
        "mqtt.conflag.reserved",
        "mqtt.conflag.retain",
        "mqtt.conflag.uname",
        "mqtt.conflag.willflag",
        "mqtt.conflags",
        "mqtt.dupflag",
        "mqtt.hdrflags",
        "mqtt.kalive",
        "mqtt.len",
        "mqtt.msg",
        "mqtt.msgid",
        "mqtt.msgtype",
        "mqtt.proto_len",
        "mqtt.protoname",
        "mqtt.qos",
        "mqtt.retain",
        "mqtt.sub.qos",
        "mqtt.suback.qos",
        "mqtt.ver",
        "mqtt.willmsg",
        "mqtt.willmsg_len",
        "mqtt.willtopic",
        "mqtt.willtopic_len",
    )
}


class ConversionError(ValueError):
    """Raised when a value cannot be converted without guessing."""


def _is_empty(value: Any) -> bool:
    return isinstance(value, str) and value == ""


def _category_match(value: Any, categories: list[Any]) -> bool:
    """Use the same pandas categorical membership semantics as the encoder."""
    try:
        return bool(pd.Categorical([value], categories=categories).codes[0] >= 0)
    except (TypeError, ValueError):
        return False


def _parse_hex_integer(value: Any) -> int:
    if not isinstance(value, str) or not value.startswith(("0x", "0X")):
        raise ConversionError("expected a hexadecimal string prefixed with 0x")
    digits = value[2:]
    if not digits or any(character not in "0123456789abcdefABCDEF" for character in digits):
        raise ConversionError("malformed hexadecimal value")
    return int(digits, 16)


def _hex_category_integer(value: Any) -> int | None:
    if isinstance(value, str) and value.startswith(("0x", "0X")):
        try:
            return _parse_hex_integer(value)
        except ConversionError:
            return None
    if isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
        value, (bool, np.bool_)
    ):
        numeric = float(value)
        if math.isfinite(numeric) and numeric.is_integer():
            return int(numeric)
    return None


def convert_hex(value: Any, categories: list[Any]) -> tuple[Any, dict[str, Any]]:
    if _is_empty(value):
        return value, {"status": "preserved_empty", "reason": "field absent"}
    try:
        parsed = _parse_hex_integer(value)
    except ConversionError as error:
        return value, {"status": "rejected", "reason": str(error)}

    matches = [
        category
        for category in categories
        if _hex_category_integer(category) == parsed
    ]
    if not matches:
        return value, {
            "status": "unseen",
            "reason": "no saved category represents the same integer",
            "parsed_integer": parsed,
        }

    # Prefer the exact saved hexadecimal representation when multiple
    # category types denote the same integer; do not invent formatting.
    hex_matches = [
        category for category in matches
        if isinstance(category, str) and category.startswith(("0x", "0X"))
    ]
    target = hex_matches[0] if hex_matches else matches[0]
    target_integer = _hex_category_integer(target)
    if target_integer != parsed:
        return value, {
            "status": "rejected",
            "reason": "conversion failed integer-preservation check",
            "parsed_integer": parsed,
        }
    return target, {
        "status": "converted",
        "reason": "saved category has the same parsed integer",
        "parsed_integer": parsed,
        "target_integer": target_integer,
    }


def convert_numeric(value: Any, dtype: str) -> tuple[Any, dict[str, Any]]:
    if _is_empty(value):
        return value, {"status": "preserved_empty", "reason": "field absent"}
    if dtype not in {"int64", "float64"}:
        return value, {
            "status": "rejected",
            "reason": f"training dtype {dtype!r} is not a supported numeric dtype",
        }
    if not isinstance(value, str) or not value.strip():
        return value, {"status": "rejected", "reason": "expected non-empty numeric text"}
    if dtype == "int64":
        try:
            converted: int | float = int(value.strip(), 10)
        except (TypeError, ValueError, OverflowError):
            return value, {
                "status": "rejected",
                "reason": "malformed or non-integral value for int64",
            }
    else:
        try:
            converted = float(value)
        except (TypeError, ValueError, OverflowError):
            return value, {"status": "rejected", "reason": "malformed numeric value"}
        if not math.isfinite(converted):
            return value, {"status": "rejected", "reason": "non-finite numeric value"}

    return converted, {
        "status": "converted",
        "reason": f"strict {dtype} parsing",
        "converted_value": converted,
    }


def convert_boolean(value: Any) -> tuple[Any, dict[str, Any]]:
    if _is_empty(value):
        return value, {"status": "preserved_empty", "reason": "field absent"}
    if not isinstance(value, str):
        return value, {"status": "rejected", "reason": "expected explicit Boolean text"}
    normalized = value.strip().casefold()
    if normalized == "true":
        converted = 1.0
    elif normalized == "false":
        converted = 0.0
    else:
        return value, {
            "status": "rejected",
            "reason": "expected recognized Boolean value True or False",
        }
    return converted, {
        "status": "converted",
        "reason": "explicit Boolean mapping",
        "converted_value": converted,
    }


def load_inputs(
    model_dir: Path = MODEL_DIR,
    test_a: Path = TEST_A,
    test_b: Path = TEST_B,
) -> tuple[list[str], dict[str, str], dict[str, list[Any]], dict[str, pd.DataFrame]]:
    features = json.loads((model_dir / "features.json").read_text(encoding="utf-8-sig"))
    manifest = json.loads(
        (model_dir / "dataset_manifest.json").read_text(encoding="utf-8-sig")
    )
    if not isinstance(features, list) or len(features) != 33:
        raise ValueError("features.json must contain exactly 33 ordered features")
    if not isinstance(manifest, list):
        raise ValueError("dataset_manifest.json has an unexpected shape")

    dtype_by_feature: dict[str, str] = {}
    for entry in manifest:
        for feature, dtype in entry["dtypes_before_category_encoding"].items():
            previous = dtype_by_feature.setdefault(feature, dtype)
            if previous != dtype:
                # mqtt.msg is not a numeric conversion candidate and may have
                # object/float source types across sources.
                if feature not in {"mqtt.msg"}:
                    raise ValueError(f"Inconsistent training dtype for {feature}")

    # The serialized pipeline references the adjacent preprocessing module.
    sys.path.insert(0, str(model_dir))
    preprocessing = joblib.load(model_dir / "preprocessing.joblib")
    categories = preprocessing["categories"]
    if set(categories) != set(features):
        raise ValueError("Saved vocabulary does not contain exactly the expected features")
    frozen_pipeline = joblib.load(model_dir / "frozen_pipeline.joblib")
    frozen_categories = frozen_pipeline.named_steps["preprocess"].categories
    for feature in features:
        if not np.array_equal(categories[feature], frozen_categories[feature]):
            raise ValueError(f"Saved artifacts disagree on categories for {feature}")

    frames = {}
    for name, path in (("A", test_a), ("B", test_b)):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False)
        if list(frame.columns) != features:
            raise ValueError(f"Test {name} CSV columns/order do not match features.json")
        frames[name] = frame
    return features, dtype_by_feature, categories, frames


def _membership_details(
    frame: pd.DataFrame, features: list[str], categories: dict[str, list[Any]]
) -> tuple[dict[str, Any], np.ndarray, dict[str, np.ndarray]]:
    by_feature: dict[str, Any] = {}
    row_compatible = np.ones(len(frame), dtype=bool)
    membership: dict[str, np.ndarray] = {}
    for feature in features:
        values = frame[feature].tolist()
        try:
            matched = pd.Categorical(values, categories=categories[feature]).codes >= 0
        except (TypeError, ValueError):
            matched = np.array(
                [_category_match(value, categories[feature]) for value in values],
                dtype=bool,
            )
        membership[feature] = matched
        row_compatible &= matched
        unmatched_counts = Counter(
            str(value) for value, is_match in zip(values, matched) if not is_match
        )
        by_feature[feature] = {
            "matched_occurrences": int(matched.sum()),
            "unmatched_occurrences": int((~matched).sum()),
            "unmatched_distinct_values": len(unmatched_counts),
            "unmatched_values": [
                {"value": value, "occurrences": count}
                for value, count in sorted(unmatched_counts.items())
            ],
        }
    return by_feature, row_compatible, membership


def _stage_transform(
    original: pd.DataFrame,
    features: list[str],
    dtype_by_feature: dict[str, str],
    categories: dict[str, list[Any]],
    enabled: set[str],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    transformed = original.copy(deep=True)
    events: dict[str, Counter[str]] = {
        feature: Counter() for feature in features
    }
    conversion_errors: dict[str, Counter[str]] = {
        feature: Counter() for feature in features
    }
    for feature in features:
        for index, value in enumerate(original[feature].tolist()):
            if feature in HEX_FEATURES and "hex" in enabled:
                converted, details = convert_hex(value, categories[feature])
            elif feature in BOOLEAN_FEATURES and "boolean" in enabled:
                converted, details = convert_boolean(value)
            elif feature in NUMERIC_FEATURES and "numeric" in enabled:
                converted, details = convert_numeric(value, dtype_by_feature[feature])
            else:
                continue
            events[feature][details["status"]] += 1
            if details["status"] == "rejected":
                conversion_errors[feature][details["reason"]] += 1
            # Invalid values are retained unchanged and therefore remain
            # incompatible; no guessed fallback is used.
            if details["status"] == "converted":
                transformed.iat[index, transformed.columns.get_loc(feature)] = converted

    metadata = {
        feature: {
            "conversion_status_counts": dict(events[feature]),
            "conversion_errors": dict(conversion_errors[feature]),
        }
        for feature in features
        if events[feature]
    }
    return transformed, metadata


def _missing_field_analysis(
    frame: pd.DataFrame, features: list[str]
) -> dict[str, Any]:
    if "mqtt.msgtype" not in frame:
        return {}
    packet_counts = Counter(frame["mqtt.msgtype"].tolist())
    return {
        "packet_type_counts": dict(sorted(packet_counts.items())),
        "empty_field_by_packet_type": {
            feature: {
                packet_type: int(
                    ((frame["mqtt.msgtype"] == packet_type) & (frame[feature] == "")).sum()
                )
                for packet_type in sorted(packet_counts)
                if int(
                    ((frame["mqtt.msgtype"] == packet_type) & (frame[feature] == "")).sum()
                )
                > 0
            }
            for feature in sorted(MQTT_FIELDS.intersection(features))
            if (frame[feature] == "").any()
        },
    }


def _run_experiment(
    name: str,
    frame: pd.DataFrame,
    features: list[str],
    dtype_by_feature: dict[str, str],
    categories: dict[str, list[Any]],
) -> tuple[dict[str, Any], pd.DataFrame]:
    stages = [
        ("original", set()),
        ("after_hexadecimal_conversion", {"hex"}),
        ("after_numeric_conversion", {"numeric"}),
        ("after_boolean_conversion", {"boolean"}),
        ("after_all_supported_conversions", {"hex", "numeric", "boolean"}),
    ]
    stage_summaries = {}
    fully_transformed = frame.copy(deep=True)
    conversion_details = {}
    for stage_name, enabled in stages:
        stage_frame, details = _stage_transform(
            frame, features, dtype_by_feature, categories, enabled
        )
        if stage_name == "after_all_supported_conversions":
            fully_transformed = stage_frame
            conversion_details = details
        feature_details, compatible, membership = _membership_details(
            stage_frame, features, categories
        )
        stage_summaries[stage_name] = {
            "compatible_records": int(compatible.sum()),
            "incompatible_records": int((~compatible).sum()),
            "feature_membership": feature_details,
            "incompatible_record_reasons": [
                {
                    "row_index_zero_based": int(index),
                    "unmatched_features": [
                        feature
                        for feature in features
                        if not membership[feature][index]
                    ],
                    "feature_reasons": [
                        {
                            "feature": feature,
                            "value": str(stage_frame.iloc[index][feature]),
                            "reason": (
                                "empty value preserved; packet-specific field is absent"
                                if _is_empty(stage_frame.iloc[index][feature])
                                else "payload value is not in the saved vocabulary"
                                if feature == "mqtt.msg"
                                else "parsed timing value is not an exact saved category"
                                if feature == "tcp.time_delta"
                                else "value is not an exact saved category"
                            ),
                        }
                        for feature in features
                        if not membership[feature][index]
                    ],
                }
                for index in np.flatnonzero(~compatible)
            ],
        }

    payload_values = frame["mqtt.msg"].tolist() if "mqtt.msg" in frame else []
    payload_unmatched = [
        str(value)
        for value in dict.fromkeys(
            value for value in payload_values if not _is_empty(value)
        )
        if not _category_match(value, categories["mqtt.msg"])
    ]
    time_values = frame["tcp.time_delta"].tolist()
    parsed_time_values = []
    time_unmatched = []
    for value in time_values:
        converted, result = convert_numeric(value, dtype_by_feature["tcp.time_delta"])
        if result["status"] == "converted":
            parsed_time_values.append(converted)
            if not _category_match(converted, categories["tcp.time_delta"]):
                time_unmatched.append(converted)
        elif not _is_empty(value):
            time_unmatched.append(str(value))

    report = {
        "records": len(frame),
        "stages": stage_summaries,
        "conversion_status": conversion_details,
        "missing_fields_by_packet_type": _missing_field_analysis(frame, features),
        "mqtt_payload": {
            "empty_occurrences": int((frame["mqtt.msg"] == "").sum()),
            "distinct_nonempty_values": int(frame.loc[frame["mqtt.msg"] != "", "mqtt.msg"].nunique()),
            "unmatched_nonempty_values": payload_unmatched,
            "payload_preserved": bool(
                fully_transformed["mqtt.msg"].tolist() == frame["mqtt.msg"].tolist()
            ),
        },
        "tcp_time_delta": {
            "empty_occurrences": int((frame["tcp.time_delta"] == "").sum()),
            "parsed_occurrences": len(parsed_time_values),
            "exact_category_matches_after_parse": sum(
                _category_match(value, categories["tcp.time_delta"])
                for value in parsed_time_values
            ),
            "unmatched_occurrences_after_parse": len(time_unmatched),
            "unmatched_values_after_parse": sorted(
                {str(value) for value in time_unmatched}
            ),
            "rounding_applied": False,
        },
    }
    return report, fully_transformed


def run_probe(
    output_dir: Path = EXPERIMENT_DIR,
    model_dir: Path = MODEL_DIR,
    test_a: Path = TEST_A,
    test_b: Path = TEST_B,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    features, dtypes, categories, frames = load_inputs(model_dir, test_a, test_b)
    results = {}
    for name in ("A", "B"):
        results[name], transformed = _run_experiment(
            name, frames[name], features, dtypes, categories
        )
        transformed.to_csv(
            output_dir / f"transformed_test_{name.lower()}.csv", index=False
        )

    summary = {
        "experiment": "Phase 2C isolated representation probe",
        "prediction_api_called": False,
        "predictions_made": False,
        "production_pipeline_modified": False,
        "normalization_scope": "isolated report/output only",
        "features": features,
        "training_dtype_manifest": dtypes,
        "input_paths": {
            "test_a": str(test_a),
            "test_b": str(test_b),
            "features_json": str(model_dir / "features.json"),
            "dataset_manifest": str(model_dir / "dataset_manifest.json"),
            "preprocessing_categories": str(model_dir / "preprocessing.joblib"),
            "frozen_pipeline": str(model_dir / "frozen_pipeline.joblib"),
        },
        "experiments": results,
    }
    (output_dir / "representation_probe_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "PHASE_2C_REPRESENTATION_PROBE_REPORT.md").write_text(
        render_report(summary), encoding="utf-8"
    )
    return summary


def render_report(summary: dict[str, Any]) -> str:
    lines = [
        "# Phase 2C Isolated Representation Probe",
        "",
        "## Scope",
        "",
        "This experiment applies only evidence-supported representation "
        "conversions in this folder. It does not call the prediction API, make "
        "predictions, mutate the saved model, or alter the production pipeline. "
        "Empty cells and MQTT payload values are preserved. Unknown values are "
        "never mapped to fallback categories. `tcp.time_delta` is parsed as "
        "float64 without rounding.",
        "",
        "Inputs:",
        "",
        *[f"- `{name}`: `{path}`" for name, path in summary["input_paths"].items()],
        "",
        "The saved category lists were checked against the preprocessing step "
        "in `frozen_pipeline.joblib`; all expected feature names/order came from "
        "`features.json`.",
        "",
        "## Compatibility by conversion stage",
        "",
        "The hexadecimal, numeric, and Boolean rows each apply only that "
        "conversion family to the original values. The final row applies "
        "all three together.",
        "",
        "| Test | Records | Original compatible | After hex | After numeric | After Boolean | All conversions | Still incompatible |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    stage_names = [
        "original",
        "after_hexadecimal_conversion",
        "after_numeric_conversion",
        "after_boolean_conversion",
        "after_all_supported_conversions",
    ]
    for name, result in summary["experiments"].items():
        counts = [result["stages"][stage]["compatible_records"] for stage in stage_names]
        lines.append(
            f"| Test {name} | {result['records']} | {counts[0]} | {counts[1]} | "
            f"{counts[2]} | {counts[3]} | {counts[4]} | "
            f"{result['stages'][stage_names[-1]]['incompatible_records']} |"
        )
    lines.extend(
        [
            "",
            "## Feature membership after all supported conversions",
            "",
            "The `unmatched distinct / occurrences` column lists exact input "
            "values not accepted by the saved encoder after all conversions. "
            "Empty values count as unmatched and remain empty.",
            "",
            "| Test | Feature | Matched occurrences | Unmatched distinct / occurrences | Unmatched values |",
            "|---|---|---:|---:|---|",
        ]
    )
    final_stage = "after_all_supported_conversions"
    for name, result in summary["experiments"].items():
        for feature, details in result["stages"][final_stage][
            "feature_membership"
        ].items():
            examples = ", ".join(
                f"`{item['value']}` ({item['occurrences']})"
                for item in details["unmatched_values"][:6]
            )
            lines.append(
                f"| {name} | `{feature}` | {details['matched_occurrences']} | "
                f"{details['unmatched_distinct_values']} / "
                f"{details['unmatched_occurrences']} | {examples or '—'} |"
            )
    lines.extend(
        [
            "",
            "## Conversion evidence and unresolved features",
            "",
            "| Test | Conversion outcomes | `tcp.time_delta` after exact numeric parse | `mqtt.msg` |",
            "|---|---|---|---|",
        ]
    )
    for name, result in summary["experiments"].items():
        conversion_counts = Counter()
        for feature_details in result["conversion_status"].values():
            conversion_counts.update(feature_details["conversion_status_counts"])
        final_features = result["stages"][final_stage]["feature_membership"]
        unmatched_occurrences = sum(
            detail["unmatched_occurrences"] for detail in final_features.values()
        )
        timing = result["tcp_time_delta"]
        payload = result["mqtt_payload"]
        lines.append(
            f"| {name} | converted {conversion_counts['converted']}; preserved empty "
            f"{conversion_counts['preserved_empty']}; rejected {conversion_counts['rejected']}; "
            f"unmatched feature-value occurrences after conversion "
            f"{unmatched_occurrences} | "
            f"{timing['exact_category_matches_after_parse']} / "
            f"{timing['parsed_occurrences']} exact category matches; "
            f"{timing['unmatched_occurrences_after_parse']} unmatched "
            f"(no rounding) | {payload['distinct_nonempty_values']} distinct "
            f"nonempty; unseen: {', '.join('`' + value + '`' for value in payload['unmatched_nonempty_values']) or 'none'} |"
        )
    lines.extend(
        [
            "",
            "## Missing MQTT fields by packet type",
            "",
            "The table reports exact empty strings from the original CSV and "
            "groups them by raw `mqtt.msgtype`; blank `mqtt.msgtype` means no "
            "decoded message type in the extraction output. No empty values "
            "were filled.",
            "",
            "| Test | Packet type counts | Fields with absence counts by packet type |",
            "|---|---|---|",
        ]
    )
    for name, result in summary["experiments"].items():
        missing = result["missing_fields_by_packet_type"]
        rows = []
        for feature, by_type in missing.get("empty_field_by_packet_type", {}).items():
            formatted = ", ".join(f"{ptype}: {count}" for ptype, count in by_type.items())
            rows.append(f"`{feature}` ({formatted})")
        lines.append(
            f"| {name} | `{json.dumps(missing.get('packet_type_counts', {}), ensure_ascii=False)}` | "
            f"{'; '.join(rows)} |"
        )
    lines.extend(
        [
            "",
            "## Incompatibility reasons",
            "",
            "A record is compatible only when all 33 feature values are exact "
            "members of their corresponding frozen category lists. Each stage "
            "stores the incompatible zero-based row indices and every "
            "unmatched feature in `representation_probe_summary.json`. "
            "Unmatched values are not automatically replaced.",
            "",
            "The staged CSVs contain the final combined conversion output only. "
            "They preserve empty strings and payload bytes-as-hex text, and "
            "leave malformed/unseen inputs unchanged.",
            "",
            "## Conclusion",
            "",
            "This probe only establishes whether the specified representation "
            "conversions improve encoder compatibility for these two captures. "
            "It does not establish prediction quality or attack detection. A "
            "separate experimental prediction test is justified only if at "
            "least one record becomes fully compatible; otherwise prediction "
            "would remain blocked by exact category rejection. A compatible "
            "record would still require explicit review of the experimental "
            "conversion rules before any model prediction.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--test-a", type=Path, default=TEST_A)
    parser.add_argument("--test-b", type=Path, default=TEST_B)
    parser.add_argument("--output-dir", type=Path, default=EXPERIMENT_DIR)
    args = parser.parse_args()
    summary = run_probe(args.output_dir, args.model_dir, args.test_a, args.test_b)
    print(
        json.dumps(
            {
                name: {
                    "records": result["records"],
                    "stage_compatible_records": {
                        stage: details["compatible_records"]
                        for stage, details in result["stages"].items()
                    },
                }
                for name, result in summary["experiments"].items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
