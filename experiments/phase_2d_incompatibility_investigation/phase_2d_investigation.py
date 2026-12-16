"""Read-only Phase 2D analysis of MQTTset timing, field missingness, payloads."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import joblib


ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_DIR = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models" / "rf_baseline_seed7" / "20261015_151127"
PHASE_2C_DIR = ROOT / "experiments" / "phase_2c_representation_probe"
PHASE_2C_SUMMARY = PHASE_2C_DIR / "representation_probe_summary.json"
TEST_A = ROOT / "results" / "filter_compatibility_20261108" / "test_a_mqtt_only.csv"
TEST_B = ROOT / "results" / "filter_compatibility_20261108" / "test_b_tcp_port.csv"

MQTT_FIELDS = [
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
]

PACKET_NAMES = {
    "1": "CONNECT",
    "2": "CONNACK",
    "3": "PUBLISH",
    "4": "PUBACK",
    "5": "PUBREC",
    "6": "PUBREL",
    "7": "PUBCOMP",
    "8": "SUBSCRIBE",
    "9": "SUBACK",
    "10": "UNSUBSCRIBE",
    "11": "UNSUBACK",
    "12": "PINGREQ",
    "13": "PINGRESP",
    "14": "DISCONNECT",
    "15": "AUTH",
}

SEMANTIC_GROUPS = {
    "CONNECT metadata": [
        "mqtt.conflag.cleansess",
        "mqtt.conflag.passwd",
        "mqtt.conflag.qos",
        "mqtt.conflag.reserved",
        "mqtt.conflag.retain",
        "mqtt.conflag.uname",
        "mqtt.conflag.willflag",
        "mqtt.conflags",
        "mqtt.kalive",
        "mqtt.proto_len",
        "mqtt.protoname",
        "mqtt.ver",
    ],
    "CONNACK metadata": [
        "mqtt.conack.flags",
        "mqtt.conack.flags.reserved",
        "mqtt.conack.flags.sp",
        "mqtt.conack.val",
    ],
    "PUBLISH/control flags and payload": [
        "mqtt.dupflag",
        "mqtt.msg",
        "mqtt.msgid",
        "mqtt.qos",
        "mqtt.retain",
    ],
    "SUBSCRIBE": ["mqtt.sub.qos"],
    "SUBACK": ["mqtt.suback.qos"],
    "Will metadata": [
        "mqtt.willmsg",
        "mqtt.willmsg_len",
        "mqtt.willtopic",
        "mqtt.willtopic_len",
    ],
    "MQTT packet header/general": ["mqtt.hdrflags", "mqtt.len", "mqtt.msgtype"],
}


def _packet_key(value: Any) -> str:
    if pd.isna(value):
        return "<missing>"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)) and float(value).is_integer():
        return str(int(value))
    text = str(value).strip()
    if text in ("", "nan", "NaN", "None"):
        return "<missing>"
    if re.fullmatch(r"[0-9]+\.0+", text):
        return str(int(float(text)))
    return text


def decimal_places(value: str) -> int | None:
    """Return written decimal places, including exponent notation."""
    try:
        parsed = Decimal(value)
    except (InvalidOperation, ValueError):
        return None
    if not parsed.is_finite():
        return None
    return max(0, -parsed.as_tuple().exponent)


def _finish_timing_distribution(
    numeric: np.ndarray,
    null_count: int,
    invalid_count: int,
    raw_counts: Counter[str],
    precision_counts: Counter[str],
    rows: int,
) -> dict[str, Any]:
    numeric = np.asarray(numeric, dtype=np.float64)
    if numeric.size:
        unique = np.unique(numeric)
        quantiles = np.quantile(numeric, [0.0, 0.25, 0.5, 0.75, 1.0])
        minimum = float(np.min(numeric))
        maximum = float(np.max(numeric))
        mean = float(np.mean(numeric))
        median = float(np.median(numeric))
    else:
        unique = np.asarray([], dtype=np.float64)
        quantiles = []
        minimum = maximum = mean = median = None
    buckets = {
        "less_than_or_equal_1us": 0,
        "greater_1us_to_100us": 0,
        "greater_100us_to_1ms": 0,
        "greater_1ms_to_10ms": 0,
        "greater_10ms_to_1s": 0,
        "at_least_1s": 0,
    }
    for value in numeric:
        absolute = abs(value)
        if absolute <= 1e-6:
            buckets["less_than_or_equal_1us"] += 1
        elif absolute <= 1e-4:
            buckets["greater_1us_to_100us"] += 1
        elif absolute <= 1e-3:
            buckets["greater_100us_to_1ms"] += 1
        elif absolute <= 1e-2:
            buckets["greater_1ms_to_10ms"] += 1
        elif absolute <= 1:
            buckets["greater_10ms_to_1s"] += 1
        else:
            buckets["at_least_1s"] += 1

    return {
        "rows": rows,
        "null_or_empty_count": null_count,
        "invalid_or_nonfinite_count": invalid_count,
        "numeric_count": int(numeric.size),
        "unique_numeric_values": int(len(unique)),
        "minimum_seconds": minimum,
        "maximum_seconds": maximum,
        "mean_seconds": mean,
        "median_seconds": median,
        "quantiles_seconds": (
            {
                "min": float(quantiles[0]),
                "q1": float(quantiles[1]),
                "median": float(quantiles[2]),
                "q3": float(quantiles[3]),
                "max": float(quantiles[4]),
            }
            if len(quantiles)
            else {}
        ),
        "absolute_magnitude_distribution": buckets,
        "written_decimal_places_distribution": dict(
            sorted(precision_counts.items(), key=lambda item: item[0])
        ),
        "unique_raw_numeric_spellings": len(raw_counts),
        "representative_values": list(raw_counts.keys())[:12],
        "most_common_values": [
            {"value": value, "count": count}
            for value, count in raw_counts.most_common(10)
        ],
    }


def timing_distribution(values: list[str] | np.ndarray) -> dict[str, Any]:
    """Summarize timing values without rounding or altering observations."""
    numeric: list[float] = []
    null_count = 0
    invalid_count = 0
    raw_counts: Counter[str] = Counter()
    precision_counts: Counter[str] = Counter()
    for raw in values:
        if pd.isna(raw) or str(raw).strip() == "":
            null_count += 1
            continue
        text = str(raw).strip()
        try:
            number = float(text)
        except (TypeError, ValueError, OverflowError):
            invalid_count += 1
            continue
        if not math.isfinite(number):
            invalid_count += 1
            continue
        numeric.append(number)
        raw_counts[text] += 1
        places = decimal_places(text)
        precision_counts[str(places) if places is not None else "unparsed"] += 1
    return _finish_timing_distribution(
        np.asarray(numeric),
        null_count,
        invalid_count,
        raw_counts,
        precision_counts,
        len(values),
    )


def decode_hex_payload(value: str) -> dict[str, Any]:
    if not value:
        return {"is_empty": True}
    try:
        payload = bytes.fromhex(value)
    except ValueError:
        return {"is_empty": False, "is_valid_hex": False}
    result: dict[str, Any] = {
        "is_empty": False,
        "is_valid_hex": True,
        "byte_length": len(payload),
    }
    try:
        result["utf8_text"] = payload.decode("utf-8")
        result["utf8_decodable"] = True
    except UnicodeDecodeError:
        result["utf8_decodable"] = False
    return result


def _empty_source_scan(label: str) -> dict[str, Any]:
    return {
        "label": label,
        "rows": 0,
        "empty_cells_by_feature": Counter(),
        "null_cells_by_feature": Counter(),
        "packet_type_counts": Counter(),
        "presence_by_packet_type": defaultdict(lambda: defaultdict(Counter)),
        "payload_counts": Counter(),
        "payload_rows": 0,
        "payload_distinct": set(),
        "timing_values": [],
    }


def _scan_csv(
    path: Path,
    label: str,
    chunksize: int = 150_000,
) -> tuple[dict[str, Any], dict[str, Any]]:
    columns = ["tcp.time_delta", *MQTT_FIELDS]
    stats = _empty_source_scan(label)
    timing_numeric_chunks: list[np.ndarray] = []
    timing_raw_counts: Counter[str] = Counter()
    timing_precision_counts: Counter[str] = Counter()
    timing_null_count = 0
    timing_invalid_count = 0
    for chunk in pd.read_csv(
        path,
        usecols=columns,
        dtype=str,
        keep_default_na=True,
        low_memory=False,
        chunksize=chunksize,
    ):
        stats["rows"] += len(chunk)
        timing_series = chunk["tcp.time_delta"]
        raw_blank = timing_series.isna()
        timing_null_count += int(raw_blank.sum())
        stats["null_cells_by_feature"]["tcp.time_delta"] += int(raw_blank.sum())
        raw_timing_counts = timing_series.dropna().astype(str).value_counts()
        for raw, count in raw_timing_counts.items():
            raw = str(raw).strip()
            try:
                number = float(raw)
            except (TypeError, ValueError, OverflowError):
                timing_invalid_count += int(count)
                continue
            if not math.isfinite(number):
                timing_invalid_count += int(count)
                continue
            timing_raw_counts[raw] += int(count)
            places = decimal_places(raw)
            timing_precision_counts[
                str(places) if places is not None else "unparsed"
            ] += int(count)
        numeric = pd.to_numeric(timing_series, errors="coerce")
        numeric_array = numeric.to_numpy(dtype=np.float64, na_value=np.nan)
        finite_array = numeric_array[np.isfinite(numeric_array)]
        if finite_array.size:
            timing_numeric_chunks.append(finite_array)

        packet_keys = chunk["mqtt.msgtype"].map(_packet_key)
        for packet_type, row_indexes in packet_keys.groupby(packet_keys).groups.items():
            idx = list(row_indexes)
            stats["packet_type_counts"][packet_type] += len(idx)
            for feature in MQTT_FIELDS:
                values = chunk.loc[idx, feature]
                nonmissing = values.notna()
                stats["null_cells_by_feature"][feature] += int((~nonmissing).sum())
                # With pandas' normal CSV NA parsing, empty source cells are null.
                stats["empty_cells_by_feature"][feature] += int((~nonmissing).sum())
                bucket = stats["presence_by_packet_type"][packet_type][feature]
                bucket["rows"] += len(idx)
                bucket["present"] += int(nonmissing.sum())
                bucket["missing"] += int((~nonmissing).sum())

        payload = chunk["mqtt.msg"].dropna().astype(str)
        stats["payload_rows"] += len(payload)
        if not payload.empty:
            counts = payload.value_counts()
            stats["payload_counts"].update(
                {str(value): int(count) for value, count in counts.items()}
            )
            stats["payload_distinct"].update(counts.index.tolist())

    timing_values = (
        np.concatenate(timing_numeric_chunks)
        if timing_numeric_chunks
        else np.asarray([], dtype=np.float64)
    )
    timing = _finish_timing_distribution(
        timing_values,
        timing_null_count,
        timing_invalid_count,
        timing_raw_counts,
        timing_precision_counts,
        stats["rows"],
    )
    stats["timing_raw_examples"] = list(timing_raw_counts.keys())[:12]
    stats["timing"] = timing
    stats["timing_raw_counts"] = dict(timing_raw_counts)
    return stats, {
        "source_file": str(path),
        "label": label,
        "rows": stats["rows"],
        "tcp_time_delta": timing,
        "mqtt_field_empty_counts": dict(stats["empty_cells_by_feature"]),
        "mqtt_field_null_counts": dict(stats["null_cells_by_feature"]),
        "packet_type_counts": dict(stats["packet_type_counts"]),
        "payload_nonnull_rows": stats["payload_rows"],
        "payload_distinct_values": len(stats["payload_distinct"]),
        "payload_examples": [
            {
                "value": value,
                "count": count,
                **decode_hex_payload(value),
            }
            for value, count in stats["payload_counts"].most_common(8)
        ],
    }


def _merge_packet_presence(
    accumulator: dict[str, Any], stats: dict[str, Any]
) -> None:
    accumulator["rows"] += stats["rows"]
    for packet, count in stats["packet_type_counts"].items():
        accumulator["packet_type_counts"][packet] += count
    for packet, fields in stats["presence_by_packet_type"].items():
        for feature, counts in fields.items():
            target = accumulator["presence_by_packet_type"][packet][feature]
            for key, count in counts.items():
                target[key] += count


def _packet_presence(frame: pd.DataFrame) -> dict[str, Any]:
    packet_keys = frame["mqtt.msgtype"].map(_packet_key)
    result: dict[str, Any] = {
        "rows": len(frame),
        "packet_type_counts": Counter(),
        "presence_by_packet_type": defaultdict(lambda: defaultdict(Counter)),
    }
    for packet_type, row_indexes in packet_keys.groupby(packet_keys).groups.items():
        indexes = list(row_indexes)
        result["packet_type_counts"][packet_type] += len(indexes)
        for feature in MQTT_FIELDS:
            values = frame.loc[indexes, feature]
            present = values.ne("") & values.notna()
            counts = result["presence_by_packet_type"][packet_type][feature]
            counts["rows"] += len(indexes)
            counts["present"] += int(present.sum())
            counts["missing"] += int((~present).sum())
    return result


def _render_presence_table(
    combined_presence: dict[str, Any],
    experiments: dict[str, Any],
) -> list[str]:
    lines = [
        "| Feature | MQTTset packet types with present values (present / rows) | "
        "Test A present types | Test B present types |",
        "|---|---|---|---|",
    ]
    for feature in MQTT_FIELDS:
        source_types = []
        for packet in sorted(
            combined_presence["presence_by_packet_type"],
            key=lambda value: (value == "<missing>", value),
        ):
            counts = combined_presence["presence_by_packet_type"][packet].get(
                feature, {}
            )
            if counts.get("present", 0):
                name = PACKET_NAMES.get(packet, packet)
                source_types.append(
                    f"{name}: {counts['present']}/{counts['rows']}"
                )
        test_tokens = []
        for name in ("A", "B"):
            presence = experiments[name]["packet_presence"]
            values = []
            for packet in sorted(
                presence["presence_by_packet_type"],
                key=lambda value: (value == "<missing>", value),
            ):
                counts = presence["presence_by_packet_type"][packet].get(
                    feature, {}
                )
                if counts.get("present", 0):
                    values.append(
                        f"{PACKET_NAMES.get(packet, packet)}: "
                        f"{counts['present']}/{counts['rows']}"
                    )
            test_tokens.append(", ".join(values) or "—")
        lines.append(
            f"| `{feature}` | {', '.join(source_types) or 'none'} | "
            f"{test_tokens[0]} | {test_tokens[1]} |"
        )
    return lines


def _load_extracted(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False)


def _summarize_payloads(
    per_source: list[dict[str, Any]],
    combined_counts: Counter[str],
    class_payload_counts: dict[str, Counter[str]],
    captured_payloads: dict[str, dict[str, Any]],
    vocabulary_category_count: int,
) -> dict[str, Any]:
    value_labels: dict[str, set[str]] = defaultdict(set)
    for label, counts in class_payload_counts.items():
        for value in counts:
            value_labels[value].add(label)
    classes_per_category = Counter(len(labels) for labels in value_labels.values())
    examples = []
    for value, count in combined_counts.most_common(12):
        classes = {
            label: counts[value]
            for label, counts in class_payload_counts.items()
            if counts[value]
        }
        examples.append(
            {
                "value": value,
                "rows": count,
                "classes": classes,
                "class_count": len(classes),
                **decode_hex_payload(value),
            }
        )
    per_class = {}
    for label, counts in class_payload_counts.items():
        total_rows = sum(counts.values())
        per_class[label] = {
            "nonempty_payload_rows": total_rows,
            "distinct_payload_values": len(counts),
            "most_common_values": [
                {"value": value, "count": count}
                for value, count in counts.most_common(5)
            ],
        }
    return {
        "training_dtype_by_source": {
            item["source_csv"]: item["mqtt_msg_training_dtype"]
            for item in per_source
        },
        "training_nonnull_payload_rows": int(sum(combined_counts.values())),
        "training_distinct_nonnull_payload_values": len(combined_counts),
        "payload_categories_appearing_in_one_class": classes_per_category.get(1, 0),
        "payload_categories_appearing_in_multiple_classes": sum(
            count for classes, count in classes_per_category.items() if classes > 1
        ),
        "classes": per_class,
        "most_common_payload_values": examples,
        "captured_payload_examples": captured_payloads,
        "interpretation": (
            "Training class association is descriptive of the source records, "
            "not a causal or held-out feature-importance analysis. Frozen "
            "category encoding uses exact values."
        ),
    }


def run_investigation(
    root: Path = ROOT,
    output_dir: Path = EXPERIMENT_DIR,
    chunksize: int = 150_000,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    model_dir = root / "models" / "rf_baseline_seed7" / "20261015_151127"
    phase2c_summary_path = (
        root
        / "experiments"
        / "phase_2c_representation_probe"
        / "representation_probe_summary.json"
    )
    phase2c_summary = json.loads(phase2c_summary_path.read_text(encoding="utf-8"))
    features = json.loads((model_dir / "features.json").read_text(encoding="utf-8-sig"))
    manifest = json.loads(
        (model_dir / "dataset_manifest.json").read_text(encoding="utf-8-sig")
    )
    if not isinstance(manifest, list):
        raise ValueError("Unexpected dataset_manifest.json shape")
    preprocessing = joblib.load(model_dir / "preprocessing.joblib")

    source_stats: list[dict[str, Any]] = []
    all_source_stats: list[dict[str, Any]] = []
    combined_presence = {
        "rows": 0,
        "packet_type_counts": Counter(),
        "presence_by_packet_type": defaultdict(lambda: defaultdict(Counter)),
    }
    combined_payload_counts: Counter[str] = Counter()
    class_payload_counts: dict[str, Counter[str]] = defaultdict(Counter)
    source_dtype_detail = []

    for entry in manifest:
        source_path = root / "data" / "Data" / "CSV" / Path(entry["file"]).name
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        label = entry["label"]
        stats, summary = _scan_csv(source_path, label, chunksize)
        all_source_stats.append(stats)
        _merge_packet_presence(combined_presence, stats)
        combined_payload_counts.update(stats["payload_counts"])
        class_payload_counts[label].update(stats["payload_counts"])

        source_dtype_detail.append(
            {
                "source_csv": source_path.name,
                "label": label,
                "rows": stats["rows"],
                "tcp_time_delta_training_dtype": entry[
                    "dtypes_before_category_encoding"
                ]["tcp.time_delta"],
                "mqtt_msg_training_dtype": entry["dtypes_before_category_encoding"][
                    "mqtt.msg"
                ],
            }
        )
        summary["source_csv"] = source_path.name
        summary["mqtt_msg_training_dtype"] = entry[
            "dtypes_before_category_encoding"
        ]["mqtt.msg"]
        source_stats.append(summary)
        print(f"Analyzed {source_path.name}: {stats['rows']:,} rows", flush=True)

    experiments = {}
    extraction_meta = {}
    for name in ("A", "B"):
        csv_path = (
            root
            / "results"
            / "filter_compatibility_20261108"
            / ("test_a_mqtt_only.csv" if name == "A" else "test_b_tcp_port.csv")
        )
        metadata_path = csv_path.with_suffix(".json")
        if not csv_path.is_file():
            raise FileNotFoundError(csv_path)
        frame = _load_extracted(csv_path)
        if list(frame.columns) != features:
            raise ValueError(f"{csv_path.name} does not match features.json")
        packet_presence = _packet_presence(frame)
        experiments[name] = {
            "csv": str(csv_path),
            "filter": "mqtt" if name == "A" else "tcp.port==1884",
            "records": len(frame),
            "packet_presence": {
                "rows": packet_presence["rows"],
                "packet_type_counts": dict(packet_presence["packet_type_counts"]),
                "presence_by_packet_type": {
                    packet: {
                        feature: dict(counts)
                        for feature, counts in fields.items()
                    }
                    for packet, fields in packet_presence[
                        "presence_by_packet_type"
                    ].items()
                },
            },
            "tcp_time_delta": timing_distribution(frame["tcp.time_delta"].tolist()),
            "mqtt_msg": {
                "empty_count": int((frame["mqtt.msg"] == "").sum()),
                "nonempty_count": int((frame["mqtt.msg"] != "").sum()),
                "distinct_nonempty_values": int(
                    frame.loc[frame["mqtt.msg"] != "", "mqtt.msg"].nunique()
                ),
                "examples": [
                    {
                        "value": value,
                        **decode_hex_payload(value),
                    }
                    for value in frame.loc[
                        frame["mqtt.msg"] != "", "mqtt.msg"
                    ].drop_duplicates().head(10)
                ],
            },
            "empty_fields_by_packet_type": {},
        }
        for packet, fields in packet_presence["presence_by_packet_type"].items():
            for feature, counts in fields.items():
                if counts["missing"]:
                    experiments[name]["empty_fields_by_packet_type"].setdefault(
                        feature, {}
                    )[packet] = counts["missing"]
        if metadata_path.is_file():
            extraction_meta[name] = json.loads(
                metadata_path.read_text(encoding="utf-8")
            )
        else:
            extraction_meta[name] = {}

    timing_by_source = {
        source["source_csv"]: source["tcp_time_delta"] for source in source_stats
    }
    # Combine per-source moments with the actual raw values by doing a bounded
    # second scan of only the time column. This preserves exact median/quantiles
    # and counts while keeping CSV parsing memory bounded.
    combined_time_values: list[np.ndarray] = []
    combined_time_spellings: Counter[str] = Counter()
    combined_precision: Counter[str] = Counter()
    combined_time_nulls = 0
    for entry in manifest:
        path = root / "data" / "Data" / "CSV" / Path(entry["file"]).name
        for chunk in pd.read_csv(
            path,
            usecols=["tcp.time_delta"],
            dtype=str,
            keep_default_na=True,
            chunksize=chunksize,
        ):
            series = chunk["tcp.time_delta"]
            combined_time_nulls += int(series.isna().sum())
            for raw, count in series.dropna().astype(str).value_counts().items():
                raw = str(raw).strip()
                combined_time_spellings[raw] += int(count)
                places = decimal_places(raw)
                combined_precision[
                    str(places) if places is not None else "unparsed"
                ] += int(count)
            numeric = pd.to_numeric(chunk["tcp.time_delta"], errors="coerce")
            finite = numeric[np.isfinite(numeric.to_numpy(dtype=np.float64, na_value=np.nan))]
            combined_time_values.append(finite.to_numpy(dtype=np.float64))
    combined_values = (
        np.concatenate(combined_time_values) if combined_time_values else np.array([])
    )
    original_timing = _finish_timing_distribution(
        combined_values,
        combined_time_nulls,
        0,
        combined_time_spellings,
        combined_precision,
        sum(item["rows"] for item in source_stats),
    )
    original_timing["training_dtype_by_source"] = {
        item["source_csv"]: item["tcp_time_delta_training_dtype"]
        for item in source_dtype_detail
    }
    original_timing["per_source"] = timing_by_source
    original_timing["saved_vocabulary_category_count"] = len(
        preprocessing["categories"]["tcp.time_delta"]
    )
    original_timing["sample_values_from_training_csvs"] = [
        value
        for stats in all_source_stats
        for value in stats["timing_raw_examples"][:3]
    ][:18]

    aggregate_nulls = Counter()
    for stats in all_source_stats:
        aggregate_nulls.update(stats["null_cells_by_feature"])
    aggregate_rows = sum(stats["rows"] for stats in all_source_stats)

    captured_payloads = {}
    for name in ("A", "B"):
        extracted = experiments[name]
        frame = _load_extracted(Path(extracted["csv"]))
        captured_payloads[name] = {
            value: decode_hex_payload(value)
            for value in frame.loc[frame["mqtt.msg"] != "", "mqtt.msg"]
            .drop_duplicates()
            .tolist()
        }
    payload = _summarize_payloads(
        source_stats,
        combined_payload_counts,
        class_payload_counts,
        captured_payloads,
        len(preprocessing["categories"]["mqtt.msg"]),
    )
    payload["training_null_or_empty_count"] = aggregate_nulls["mqtt.msg"]
    payload_categories = preprocessing["categories"]["mqtt.msg"]
    payload["saved_vocabulary_category_count"] = len(payload_categories)
    payload["saved_numeric_zero_category_present"] = any(
        isinstance(category, (int, float, np.integer, np.floating))
        and not pd.isna(category)
        and float(category) == 0.0
        for category in payload_categories
    )
    payload["test_a"] = experiments["A"]["mqtt_msg"]
    payload["test_b"] = experiments["B"]["mqtt_msg"]
    payload["encoder_behavior"] = (
        "FrozenCategoryEncoder uses exact pandas categorical membership; a new "
        "payload category is rejected."
    )

    pcap_paths = []
    for suffix in ("*.pcap", "*.pcapng", "*.cap"):
        pcap_paths.extend(str(path) for path in root.glob(suffix))
    data_dir = root / "data"
    if data_dir.exists():
        pcap_paths.extend(
            str(path)
            for path in data_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in {".pcap", ".pcapng", ".cap"}
        )
    pcap_paths = sorted(set(pcap_paths))

    registry_evidence = {
        "source": "installed TShark -G fields output inspected during this phase",
        "tshark_version": "TShark (Wireshark) 4.6.9 (v4.6.9-0-g2d548b197c75).",
        "tcp.time_delta": {
            "field_type": "FT_RELATIVE_TIME",
            "description": "Time delta from previous frame in this TCP stream",
        },
        "mqtt.msg": {
            "field_type": "FT_BYTES",
            "description": "MQTT message payload bytes",
        },
        "mqtt.msgtype": {
            "field_type": "FT_UINT8",
            "display_base": "BASE_DEC",
        },
    }

    summary = {
        "phase": "2D",
        "read_only": True,
        "predictions_made": False,
        "model_modified": False,
        "features": features,
        "inputs": {
            "phase_2c_report": str(
                root
                / "experiments"
                / "phase_2c_representation_probe"
                / "PHASE_2C_REPRESENTATION_PROBE_REPORT.md"
            ),
            "phase_2c_code": str(
                root
                / "experiments"
                / "phase_2c_representation_probe"
                / "representation_probe.py"
            ),
            "phase_2c_summary": str(phase2c_summary_path),
            "features_json": str(model_dir / "features.json"),
            "dataset_manifest": str(model_dir / "dataset_manifest.json"),
            "preprocessing_implementation": str(model_dir / "preprocessing.py"),
            "training_script": str(model_dir / "train_rf.py"),
            "test_a_csv": str(TEST_A),
            "test_b_csv": str(TEST_B),
            "original_dataset_csvs": [
                str(root / "data" / "Data" / "CSV" / Path(e["file"]).name)
                for e in manifest
            ],
            "pcap_files_found_at_root_and_data": pcap_paths,
        },
        "original_dataset": {
            "rows_scanned": aggregate_rows,
            "by_source": source_stats,
            "training_dtype_by_source": source_dtype_detail,
            "missing_counts_by_feature": dict(aggregate_nulls),
            "tcp_time_delta": original_timing,
            "mqtt_msg": payload,
            "packet_presence": {
                "packet_type_counts": dict(combined_presence["packet_type_counts"]),
                "by_packet_type": {
                    packet: {
                        feature: dict(counts)
                        for feature, counts in sorted(fields.items())
                    }
                    for packet, fields in sorted(
                        combined_presence["presence_by_packet_type"].items()
                    )
                },
                "packet_names": PACKET_NAMES,
            },
        },
        "extracted_tests": experiments,
        "extraction_metadata": extraction_meta,
        "tshark_field_registry": registry_evidence,
        "phase_2c_results": {
            name: {
                "records": phase2c_summary["experiments"][name]["records"],
                "compatible_after_all_supported_conversions": phase2c_summary[
                    "experiments"
                ][name]["stages"]["after_all_supported_conversions"][
                    "compatible_records"
                ],
            }
            for name in ("A", "B")
        },
        "source_pipeline_findings": {
            "training_reader": (
                "train_rf.py uses pandas read_csv(low_memory=False), then "
                "fillna(0), then category conversion."
            ),
            "current_extractor": (
                "Project extractor uses TShark -T fields with 33 -e fields; "
                "it reads output as dtype=str and preserves empty cells. "
                "Current extraction reports identify TShark 4.6.9."
            ),
            "original_mqttset_command_or_version": "not located in project files",
            "original_mqttset_display_filter": "not located in project files",
            "original_mqttset_pcaps_found": False,
            "current_project_pcap_files": pcap_paths,
            "current_test_filters": {
                "A": "mqtt",
                "B": "tcp.port==1884",
            },
        },
    }
    (output_dir / "phase_2d_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "PHASE_2D_INVESTIGATION_REPORT.md").write_text(
        render_report(summary), encoding="utf-8"
    )
    return summary


def render_report(summary: dict[str, Any]) -> str:
    original = summary["original_dataset"]
    timing = original["tcp_time_delta"]
    source = original["by_source"]
    payload = original["mqtt_msg"]
    combined_presence = {
        "presence_by_packet_type": original["packet_presence"]["by_packet_type"]
    }
    experiments = summary["extracted_tests"]
    lines = [
        "# Phase 2D: Remaining Feature Incompatibility Investigation",
        "",
        "## Executive summary",
        "",
        "This is a read-only evidence investigation. It scanned all "
        f"**{original['rows_scanned']:,}** original MQTTset rows and examined "
        "the Phase 2C Test A and Test B extracted CSVs. No prediction was "
        "made, no values were normalized, and no existing model or pipeline "
        "file was modified.",
        "",
        f"- The model manifest records `tcp.time_delta` as `float64` after "
        f"`fillna(0)` in all six sources. The full-source scan found "
        f"{timing['unique_numeric_values']:,} distinct "
        f"numeric values, min {timing['minimum_seconds']}, max "
        f"{timing['maximum_seconds']} seconds, mean {timing['mean_seconds']}, "
        f"median {timing['median_seconds']}. Test A and B have "
        f"{summary['extracted_tests']['A']['tcp_time_delta']['unique_numeric_values']} "
        "and "
        f"{summary['extracted_tests']['B']['tcp_time_delta']['unique_numeric_values']} "
        "unique values; Phase 2C matched only 4/21 and 12/70 exact numeric "
        "categories without rounding.",
        f"- Original MQTT fields use blank CSV cells parsed as pandas nulls. "
        f"Training then applies `fillna(0)`. TShark extraction preserves blank "
        f"cells as empty strings. The source has "
        f"{original['missing_counts_by_feature'].get('mqtt.msgtype', 0):,} "
        "missing `mqtt.msgtype` cells; Test B has 49 rows with no message "
        "type, while Test A's `-Y mqtt` output has none.",
        f"- The manifest's post-fill dtype for `mqtt.msg` is `object` in "
        f"payload-bearing sources and `float64` in files with no non-null "
        f"payload values; raw CSV parser dtypes were not recorded. The source "
        f"contains {payload['training_distinct_nonnull_payload_values']:,} "
        f"distinct non-null payload values and "
        f"{payload['training_null_or_empty_count']:,} null/empty cells. The "
        "saved model uses exact category membership; both nonempty Test A/B "
        "payloads are new categories.",
        "",
        "## Scope, files, and limits",
        "",
        f"Phase 2C inputs were read from `{summary['inputs']['phase_2c_report']}`, "
        f"`{summary['inputs']['phase_2c_code']}`, and "
        f"`{summary['inputs']['phase_2c_summary']}`. Original sources, "
        "features, training manifest, and training/preprocessing implementation "
        "are listed in `phase_2d_summary.json`.",
        "",
        "The project contains the user-provided `mqttguard_test.pcap` but no "
        "original MQTTset PCAPs or historical exporter script/command. "
        "Accordingly, same-packet timing, payload, and missing-field behavior "
        "cannot be compared with the source CSVs.",
        "",
        "## Investigation A — `tcp.time_delta`",
        "",
        "### Full original source statistics",
        "",
        "| Source CSV | Label | Rows | Manifest dtype (after fillna) | Nulls | Unique numeric values | Min (s) | Max (s) | Mean (s) | Median (s) |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in source:
        t = item["tcp_time_delta"]
        dtype = next(
            row["tcp_time_delta_training_dtype"]
            for row in summary["original_dataset"]["training_dtype_by_source"]
            if row["source_csv"] == item["source_csv"]
        )
        lines.append(
            f"| `{item['source_csv']}` | {item['label']} | {item['rows']:,} | "
            f"{dtype} | {t['null_or_empty_count']:,} | "
            f"{t['unique_numeric_values']:,} | {t['minimum_seconds']} | "
            f"{t['maximum_seconds']} | {t['mean_seconds']} | {t['median_seconds']} |"
        )
    lines.extend(
        [
            "",
            f"Combined: {timing['numeric_count']:,} numeric observations; "
            f"{timing['unique_numeric_values']:,} distinct values; range "
            f"{timing['minimum_seconds']} to {timing['maximum_seconds']} s; "
            f"mean {timing['mean_seconds']} s; median {timing['median_seconds']} s.",
            "",
            "Written decimal-place distribution is based on the CSV text before "
            "numeric parsing (including scientific notation): "
            f"`{json.dumps(timing['written_decimal_places_distribution'], ensure_ascii=False)}`.",
            "",
            "Magnitude distribution uses absolute delta: "
            f"`{json.dumps(timing['absolute_magnitude_distribution'])}`.",
            "",
            "Representative source values: "
            + ", ".join(f"`{value}`" for value in timing["sample_values_from_training_csvs"][:12])
            + ".",
            "",
            "| Dataset/capture | Rows | Null/empty | Unique numeric values | Min (s) | Max (s) | Mean (s) | Median (s) | Representative raw spellings |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for name, details in [
        ("Test A (`-Y mqtt`)", summary["extracted_tests"]["A"]["tcp_time_delta"]),
        ("Test B (`tcp.port==1884`)", summary["extracted_tests"]["B"]["tcp_time_delta"]),
    ]:
        lines.append(
            f"| {name} | {details['rows']} | {details['null_or_empty_count']} | "
            f"{details['unique_numeric_values']} | {details['minimum_seconds']} | "
            f"{details['maximum_seconds']} | {details['mean_seconds']} | "
            f"{details['median_seconds']} | "
            f"{', '.join('`'+value+'`' for value in details['representative_values'][:5])} |"
        )
    lines.extend(
        [
            "",
            "### Meaning and reproducibility",
            "",
            f"The installed TShark 4.6.9 field registry reports "
            f"`tcp.time_delta` as `{summary['tshark_field_registry']['tcp.time_delta']['field_type']}` "
            "and describes it as “Time delta from previous frame in this TCP "
            "stream.” This is a relative time to the preceding frame in the "
            "TCP stream, not the preceding row after a display filter. The "
            "prior Phase 2B frame inspection found TCP setup frames before the "
            "first MQTT packet and showed the first emitted MQTT frame's delta "
            "was relative to that stream sequence.",
            "",
            "**Confirmed:** the current TShark field definition is stream-frame "
            "relative time; all six original training columns are manifested "
            "as `float64` after training's `fillna(0)` and before category "
            "encoding; "
            "the full source has "
            f"{timing['unique_numeric_values']:,} distinct values; the Phase "
            "2C exact category diagnostic found many capture values outside "
            "that vocabulary without rounding.",
            "",
            "**Reasonable explanations, not proven:** values may differ because "
            "the independent captures have different timestamps, packet order, "
            "stream context, capture points, dropped packets, or reassembled "
            "traffic. TShark version, precision settings, and export behavior "
            "may also differ. A display filter changes emitted rows but does "
            "not redefine what “previous frame in this TCP stream” means.",
            "",
            "**Unknown:** whether the MQTTset CSVs were extracted with the same "
            "field version/settings and what exact source PCAP timestamps and "
            "stream boundaries produced each row. Reproducing timing exactly "
            "requires at minimum the original PCAPs and extraction settings; "
            "same-PCAP output comparison is necessary to separate exporter "
            "differences from capture differences. No rounding, truncation, or "
            "quantization was performed.",
            "",
            "## Investigation B — MQTT missing fields",
            "",
            "### Original CSV missing-value representation and preprocessing",
            "",
            "In the original CSVs, blank cells parse as pandas null values. The "
            "training script uses `pd.read_csv(..., low_memory=False)`, then "
            "`fillna(0)`, and category-encodes the resulting values. Thus "
            "missing fields become numeric zero in the training matrix. This "
            "does not prove an original blank meant protocol zero; it is the "
            "documented preprocessing rule. Current extraction uses "
            "`dtype=str`, `keep_default_na=False`, preserving absent fields as "
            "`\"\"`; it does not perform the same null conversion. Dtypes in "
            "the model manifest are recorded after `fillna(0)` and before "
            "category encoding; they are not raw CSV parser dtypes.",
            "",
            f"The complete-source `mqtt.msgtype` count is "
            f"{original['missing_counts_by_feature'].get('mqtt.msgtype', 0):,} "
            f"missing of {original['rows_scanned']:,} rows. Original packet "
            "type counts are shown in the JSON summary; an explicit missing "
            "message type is a separate `<missing>` group.",
            "",
            "### Empirical feature presence by packet type",
            "",
            "Counts are observed in the CSVs, not universal protocol rules. "
            "A row is present when the parsed source cell is non-null; in the "
            "PCAP CSV it is present when the raw cell is non-empty. Packet type "
            "names are standard MQTT control-packet names; `AUTH` is type 15.",
            "",
            *_render_presence_table(
                combined_presence,
                {
                    name: {
                        "packet_presence": {
                            "presence_by_packet_type": {
                                packet: {
                                    field: Counter(counts)
                                    for field, counts in fields.items()
                                }
                                for packet, fields in value["packet_presence"][
                                    "presence_by_packet_type"
                                ].items()
                            }
                        }
                    }
                    for name, value in experiments.items()
                },
            ),
            "",
            "In general, the observed source data supports CONNECT fields on "
            "message type 1, CONNACK fields on type 2, publish payload/QoS "
            "fields on type 3, subscription QoS fields on types 8/9, and "
            "header/type fields on decoded MQTT packets. The exact presence "
            "counts (including exceptions and missing message types) are in "
            "`phase_2d_summary.json`; no absent field was filled during this "
            "investigation.",
            "",
            "### Test filters and interpretation of empty values",
            "",
            f"Test A uses display filter `{experiments['A']['filter']}` and "
            f"contains {experiments['A']['records']} rows, all with decoded "
            "`mqtt.msgtype`. "
            f"Test B uses `{experiments['B']['filter']}` and "
            f"contains {experiments['B']['records']} rows, including "
            f"{experiments['B']['packet_presence']['packet_type_counts'].get('<missing>', 0)} "
            "with no decoded message type. Test A therefore excludes TCP "
            "frames not dissected as MQTT; Test B retains them, which creates "
            "additional empty MQTT columns. Neither filter is established as "
            "the historical MQTTset export filter.",
            "",
            "Packet-specific fields have expected absences when their control "
            "packet does not carry them. For example, CONNECT metadata "
            "(`mqtt.conflag.*`, `mqtt.kalive`, protocol name/version) is "
            "normally associated with CONNECT; CONNACK fields with CONNACK; "
            "`mqtt.sub.qos` with SUBSCRIBE; `mqtt.suback.qos` with SUBACK; "
            "and message payload with PUBLISH. `mqtt.msgid` depends on packet "
            "type and QoS. These are semantic expectations; exact observed "
            "presence is tabulated above.",
            "",
            "The four `mqtt.will*` fields are empty in every source row. This "
            "shows that the CSVs provide no non-null Will-field examples; it "
            "does not establish whether the captures lacked Will CONNECT "
            "packets or the historical exporter omitted those fields.",
            "",
            "An empty cell does **not** by itself distinguish a packet that "
            "does not define the field from a dissector omission, an "
            "undecoded/non-MQTT TCP frame, malformed/truncated traffic, or an "
            "export option that omitted a value. The packet-type presence "
            "table establishes association in these CSVs, not the cause for "
            "each empty cell. Frame-level dissection of the current PCAP can "
            "explain this capture; original PCAPs are needed to explain "
            "training-side packet contents.",
            "",
            "## Investigation C — `mqtt.msg` payload",
            "",
            "| Source | Label | Training manifest dtype (after fillna) | Rows | Null/empty | Non-null payload rows | Distinct non-null payload values |",
            "|---|---|---|---:|---:|---:|---:|",
        ]
    )
    for item in source:
        lines.append(
            f"| `{item['source_csv']}` | {item['label']} | "
            f"{item['mqtt_msg_training_dtype']} | {item['rows']:,} | "
            f"{item['mqtt_field_null_counts'].get('mqtt.msg', 0):,} | "
            f"{item['payload_nonnull_rows']:,} | {item['payload_distinct_values']:,} |"
        )
    lines.extend(
        [
            "",
            f"Across the six source files, there are "
            f"{payload['training_distinct_nonnull_payload_values']:,} distinct "
            f"non-null payload values, "
            f"{payload['training_null_or_empty_count']:,} null/empty rows and "
            f"{payload['saved_vocabulary_category_count']:,} saved model "
            "categories; numeric zero is "
            f"{'present' if payload['saved_numeric_zero_category_present'] else 'not present'} "
            "in that vocabulary. "
            "Representative frequent original values:",
            "",
            "| Original `mqtt.msg` example | Rows | Labels observed | Conditional hex interpretation (not established for historical export) |",
            "|---|---:|---|---|",
        ]
    )
    for item in payload["most_common_payload_values"][:10]:
        interpretation = (
            f"{item.get('byte_length')} bytes; UTF-8 "
            f"`{item.get('utf8_text')}`"
            if item.get("utf8_decodable")
            else f"{item.get('byte_length')} bytes; not valid UTF-8"
            if item.get("is_valid_hex")
            else "not hex-decodable"
        )
        labels = ", ".join(
            f"{label}: {count}" for label, count in item["classes"].items()
        )
        lines.append(
            f"| `{item['value'][:80]}` | {item['rows']:,} | {labels} | "
            f"{interpretation} |"
        )
    lines.extend(
        [
            "",
            "The original examples are shown as raw CSV strings. Some may "
            "happen to be valid hexadecimal, but that alone does not establish "
            "their historical encoding. The current TShark registry describes "
            "`mqtt.msg` as `FT_BYTES`. Phase 2B/2C inspection decoded the two "
            "capture payload examples as UTF-8 `MQTTGuard test message` and "
            "`Temperature: 28`; the extracted CSV itself retains the bytes as "
            "hexadecimal text. No evidence shows that UTF-8 decoding, escaping, "
            "or a different display format would turn these distinct bytes into "
            "a known source payload.",
            "",
            f"Of the {payload['training_distinct_nonnull_payload_values']:,} "
            "distinct source payload strings, "
            f"{payload['payload_categories_appearing_in_one_class']:,} occur "
            "in one class only and "
            f"{payload['payload_categories_appearing_in_multiple_classes']:,} "
            "are observed in more than one class. Per-class most frequent "
            "payloads and class distributions are in the JSON summary. This "
            "is descriptive source association, not proof of predictive "
            "importance; the category encoder represents payloads by exact "
            "category IDs and rejects any unseen payload.",
            "",
            "This is a substantial generalization risk: new MQTT payload "
            f"content is likely to be novel under an exact "
            f"{payload['saved_vocabulary_category_count']:,}-category "
            "vocabulary. The current model may reject new payload values before "
            "classification. This report does not remove the field, modify "
            "the vocabulary, or test a substitute.",
            "",
            "## Investigation D — original extraction pipeline",
            "",
            "| Topic | Confirmed evidence | Unknown / limitation |",
            "|---|---|---|",
            "| Tool family | MQTTset source columns match Wireshark/TShark field names; project papers/reports and project extraction docs identify TShark as the feature source/tool family. Current extractor is explicitly TShark-based. | Exact historical MQTTset TShark version and command are not recorded in the available project files. |",
            "| Current TShark version | Test A/B metadata record TShark 4.6.9; installed field registry was inspected at 4.6.9. | This says nothing about the version used to create MQTTset. |",
            "| Current field export | Current project extractor uses `-T fields`, a header, comma separator, double-quote quoting and one `-e` per feature; it preserves strings and empty fields. | The original dataset exporter’s `-T`, `-E`, `-e`, occurrence, aggregation, and separator options were not found. |",
            "| Current filters | Test A is `-Y mqtt`; Test B is `-Y tcp.port==1884`; both use decode-as `tcp.port==1884,mqtt` per experiment record. | Historical MQTTset display filter and row-selection rules are unknown. Neither test is claimed to reproduce them. |",
            "| Timing settings | Current field is stream-relative `tcp.time_delta`; original training dtype is float64. | Capture timestamp precision, original capture point, stream assignment, ordering, and any historical rounding/export setting are not documented. |",
            "| Original PCAPs/scripts | `data/Data/CSV/` contains the six source CSVs; project search found no original MQTTset PCAP or source exporter script. The project’s `mqttguard_test.pcap` is the current independent test capture. | The original PCAPs and exact CSV-to-frame alignment are needed for direct comparison. |",
            "",
            "The current `FEATURE_EXTRACTION_README.md` and `src/README.md` document "
            "MQTTGuard's present extractor, not necessarily the historical "
            "MQTTset export. The source dataset's TShark lineage is consistent "
            "with field names and project references, but missing original "
            "commands/settings must not be invented.",
            "",
            "## Confirmed facts vs. explanations",
            "",
            "### Confirmed",
            "",
            "- The full training data is six CSV files, with row counts and "
            "labels in the model manifest; all were scanned read-only.",
            "- `tcp.time_delta` is `float64` in all six training manifests and "
            "is documented by the installed TShark registry as previous-frame "
            "delta within a TCP stream.",
            "- Training preprocessing fills pandas nulls with numeric zero "
            "before frozen category encoding. The extractor preserves missing "
            "cells as empty strings.",
            "- Test A and Test B differ in packet population; B includes records "
            "with empty `mqtt.msgtype` that are not in A.",
            "- `mqtt.msg` is a bytes field according to the installed TShark "
            "registry; the current extraction output is hex text; saved "
            "encoder category lookup is exact.",
            "- The original MQTTset PCAPs and exact historical export settings "
            "were not located in the project.",
            "",
            "### Reasonable but unproven explanations",
            "",
            "- Timing differences likely reflect independent capture timelines "
            "and potentially different stream history, ordering, capture "
            "points, packet drops, or precision settings.",
            "- Empty MQTT fields often correspond to packet types that do not "
            "contain the field, but each empty cannot be attributed without "
            "frame-level dissection context.",
            "- Payload content in a new capture is likely to differ from the "
            "training corpus; exact category encoding makes that a generalization "
            "barrier, not a byte-format issue.",
            "",
            "## Additional evidence required",
            "",
            "1. Obtain original MQTTset PCAP(s), ideally with matching source CSV "
            "and frame numbers.",
            "2. Obtain the original exporter script/command, TShark version, "
            "decode-as settings, display filter, field occurrence options, "
            "timestamp resolution, and CSV NA policy.",
            "3. Re-run the historical and current TShark configurations on the "
            "same original PCAP and align fields per frame, especially "
            "`tcp.time_delta`, `mqtt.msg`, `mqtt.msgtype`, and missing fields.",
            "4. Inspect the 49 Test B records with no MQTT message type directly "
            "in TShark dissection details to distinguish setup/control TCP "
            "frames, non-MQTT data, and malformed/truncated packets.",
            "5. If payload/class association matters, evaluate it on a proper "
            "held-out split with leakage controls; raw category frequency is "
            "not a substitute for feature importance or generalization testing.",
            "",
            "## Recommendations by unresolved feature",
            "",
            "| Feature | Reproducible safely with current extraction? | Original PCAP/config needed? | Future preprocessing redesign? | Risk for unseen live traffic |",
            "|---|---|---|---|---|",
            "| `tcp.time_delta` | The current field can be extracted, but exact training categories cannot be reliably reproduced across independent captures. Do not round or substitute. | **Yes** to establish historical precision and same-frame semantics; original PCAP/config is the strongest next evidence. | Likely needed if exact float categories are retained as a categorical feature; continuous numeric handling may generalize better but requires a new model evaluation. | High: new stream timing values are likely outside a finite exact vocabulary. |",
            "| Missing MQTT-specific fields | Current extraction can preserve the absent field, but safely matching training behavior requires determining whether blank means field-inapplicable, undecoded, malformed, or export omission. | Needed to reproduce original packet population and source missing conventions; current PCAP frame dissection can explain this capture only. | Possibly: explicit missingness / applicability semantics may be preferable to treating all absence as zero, but this changes preprocessing and requires evaluation. | Medium-high: packet types naturally omit many fields; inconsistent handling causes rejection or misleading semantics. |",
            "| `mqtt.msg` | Current extractor can export payload bytes, but cannot ensure new payload text is an existing exact category. | Original paired PCAPs/config help distinguish representation from content; new payloads remain novel regardless. | Likely required if the system must accept arbitrary new payloads (e.g. payload-derived features, byte/text representation with principled unknown handling) and entails a new model version. | Very high: exact high-cardinality payload categories will reject ordinary novel messages. |",
            "",
            "## Artifacts and verification",
            "",
            "New artifacts are limited to this directory: "
            "`phase_2d_investigation.py`, `test_phase_2d_investigation.py`, "
            "`PHASE_2D_INVESTIGATION_REPORT.md`, and `phase_2d_summary.json`.",
            "",
            "The investigation is read-only with respect to the model, "
            "preprocessing, source CSVs, extractor, API, dashboard, and prior "
            "reports. It does not retrain, normalize, or run prediction tests.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=EXPERIMENT_DIR)
    parser.add_argument("--chunksize", type=int, default=150_000)
    args = parser.parse_args()
    result = run_investigation(args.root, args.output_dir, args.chunksize)
    print(
        json.dumps(
            {
                "rows_scanned": result["original_dataset"]["rows_scanned"],
                "tcp_time_delta": {
                    "unique": result["original_dataset"]["tcp_time_delta"][
                        "unique_numeric_values"
                    ],
                    "min": result["original_dataset"]["tcp_time_delta"][
                        "minimum_seconds"
                    ],
                    "max": result["original_dataset"]["tcp_time_delta"][
                        "maximum_seconds"
                    ],
                    "mean": result["original_dataset"]["tcp_time_delta"][
                        "mean_seconds"
                    ],
                    "median": result["original_dataset"]["tcp_time_delta"][
                        "median_seconds"
                    ],
                },
                "mqtt_msg_distinct": result["original_dataset"]["mqtt_msg"][
                    "training_distinct_nonnull_payload_values"
                ],
                "outputs": [
                    str(args.output_dir / "phase_2d_summary.json"),
                    str(args.output_dir / "PHASE_2D_INVESTIGATION_REPORT.md"),
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
