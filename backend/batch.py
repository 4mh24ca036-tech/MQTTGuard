"""Batch CSV classification built on the already-loaded saved model.

This module only reads the loaded artifacts: it never fits, retrains, reorders or
rewrites the baseline model. Every uploaded row is reported exactly once, so the
four outcome buckets always add up to the input count:

``classified`` (MQTT-eligible and predicted) + ``rejected`` (the frozen encoder
refused the values) + ``not_eligible`` (predicted, but the row carries no MQTT
evidence) + ``error`` (unexpected processing failure) == ``total_records``.

The model output is kept for non-eligible rows as technical detail, but the
record's status says it is not an MQTT-specific classification.
"""

from __future__ import annotations

import io
import math
import time
from dataclasses import dataclass
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from backend.canonicalize import canonicalise_frame, text_features, unsupported_rows
from backend.eligibility import (
    STATUSES,
    Eligibility,
    assess_frame,
)
from backend.model import ModelArtifacts, class_name_for


CHUNK_SIZE = 2000
MAX_RESULT_ROWS = 20_000
MAX_REJECTED_ROWS = 500
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
# Column names that are accepted as a dataset label, matching the single-row view.
LABEL_COLUMNS = frozenset({"label", "class", "class_name", "attack", "attack_type", "target"})


class InvalidCsvError(ValueError):
    """Raised when the uploaded file cannot be read as a model feature CSV."""


class BatchRecord(BaseModel):
    """One uploaded row and what happened to it."""

    row_number: int = Field(description="1-based data row number in the uploaded file")
    dataset_label: str | None = None
    status: Literal["classified", "rejected", "not_eligible", "error"]
    eligibility: str = Field(description="mqtt, no_payload, payload_without_mqtt, invalid_mqtt or undetermined")
    eligibility_detail: str = ""
    prediction: str | None = Field(
        default=None, description="Model output; for not_eligible rows this is a TCP-level guess"
    )
    class_id: int | None = None
    rejection_reason: str | None = None


class RejectedRecord(BaseModel):
    """A row the frozen preprocessing refused, with its own message."""

    row_number: int
    reason: str
    kind: Literal["unsupported_value", "processing_error"] = "unsupported_value"
    eligibility: str = "undetermined"


class BatchSummary(BaseModel):
    """Aggregate batch result plus the traceable per-row detail."""

    file_name: str
    total_records: int
    mqtt_eligible_records: int = Field(
        description="Rows with MQTT evidence, whatever the model outcome"
    )
    classified_records: int = Field(description="MQTT-eligible and predicted")
    rejected_records: int = Field(description="Values refused by the frozen encoder")
    not_eligible_records: int = Field(description="Predicted, but no MQTT evidence")
    error_records: int = 0
    prediction_counts: dict[str, int]
    ineligible_prediction_counts: dict[str, int]
    legitimate_records: int
    suspicious_records: int
    eligibility_counts: dict[str, int]
    normalised_values: dict[str, int] = Field(
        default_factory=dict,
        description="Fill tokens rewritten as the saved numeric zero, per feature",
    )
    processing_seconds: float
    records_per_second: float
    label_column: str | None = None
    chunk_size: int
    records: list[BatchRecord]
    records_truncated: bool
    rejected: list[RejectedRecord]
    rejected_truncated: bool


@dataclass
class _Outcome:
    """What the frozen pipeline did with one row."""

    kind: Literal["ok", "rejected", "error"]
    class_name: str | None = None
    class_id: int | None = None
    reason: str | None = None


def analyse_csv(
    text: str,
    artifacts: ModelArtifacts,
    *,
    file_name: str,
    chunk_size: int = CHUNK_SIZE,
    max_result_rows: int = MAX_RESULT_ROWS,
    max_rejected_rows: int = MAX_REJECTED_ROWS,
    canonicalise: bool = True,
) -> BatchSummary:
    """Classify every record of a CSV using the frozen model and preprocessing."""
    content = text[1:] if text.startswith("\ufeff") else text
    if not content.strip():
        raise InvalidCsvError("The uploaded file is empty.")

    try:
        header = pd.read_csv(io.StringIO(content), nrows=0)
    except Exception as error:  # pandas raises parser specific exceptions
        raise InvalidCsvError(f"The uploaded file is not readable as CSV: {error}") from error

    columns = [str(column) for column in header.columns]
    missing = [name for name in artifacts.features if name not in columns]
    if missing:
        raise InvalidCsvError("Missing required model features: " + ", ".join(missing))

    label_columns = [name for name in columns if name.strip().lower() in LABEL_COLUMNS]
    # Only an unambiguous label column is used; labels are never inferred otherwise.
    label_column = label_columns[0] if len(label_columns) == 1 else None

    prediction_counts = {name: 0 for name in artifacts.label_mapping}
    ineligible_counts = {name: 0 for name in artifacts.label_mapping}
    eligibility_counts = {status: 0 for status in STATUSES}
    normalised_values: dict[str, int] = {}

    records: list[BatchRecord] = []
    rejected: list[RejectedRecord] = []
    total_records = 0
    classified_records = 0
    rejected_records = 0
    not_eligible_records = 0
    error_records = 0
    mqtt_eligible_records = 0
    row_offset = 0
    started = time.perf_counter()

    try:
        # Text-vocabulary features are read as text so that a chunk which happens
        # to be all digits is not parsed into a lossy float (see canonicalize).
        dtypes = {name: "str" for name in text_features(artifacts)} if canonicalise else None
        reader = pd.read_csv(
            io.StringIO(content), chunksize=chunk_size, low_memory=False, dtype=dtypes
        )
        for chunk in reader:
            frame = chunk[artifacts.features]
            labels = chunk[label_column] if label_column else None
            if canonicalise:
                frame, normalised = canonicalise_frame(frame, artifacts)
                for name, count in normalised.items():
                    normalised_values[name] = normalised_values.get(name, 0) + count

            eligibilities = assess_frame(frame)
            for position, outcome in enumerate(_predict_chunk(artifacts, frame)):
                row_number = row_offset + position + 1
                dataset_label = _label_value(labels, position) if labels is not None else None
                eligibility: Eligibility = eligibilities[position]
                eligibility_counts[eligibility.status] = (
                    eligibility_counts.get(eligibility.status, 0) + 1
                )

                status: Literal["classified", "rejected", "not_eligible", "error"]
                prediction: str | None = None
                class_id: int | None = None
                rejection_reason: str | None = None
                reason_kind: Literal["unsupported_value", "processing_error"] = (
                    "unsupported_value"
                )

                if outcome.kind == "ok":
                    prediction, class_id = outcome.class_name, outcome.class_id
                    if eligibility.eligible:
                        status = "classified"
                        classified_records += 1
                        mqtt_eligible_records += 1
                        prediction_counts[prediction] = prediction_counts.get(prediction, 0) + 1
                    else:
                        status = "not_eligible"
                        not_eligible_records += 1
                        ineligible_counts[prediction] = ineligible_counts.get(prediction, 0) + 1
                elif outcome.kind == "rejected":
                    status = "rejected"
                    rejected_records += 1
                    rejection_reason = outcome.reason
                    if eligibility.eligible:
                        mqtt_eligible_records += 1
                else:
                    status = "error"
                    error_records += 1
                    rejection_reason = outcome.reason
                    reason_kind = "processing_error"

                if status in ("rejected", "error"):
                    if len(rejected) < max_rejected_rows:
                        rejected.append(
                            RejectedRecord(
                                row_number=row_number,
                                reason=rejection_reason or "Unknown failure",
                                kind=reason_kind,
                                eligibility=eligibility.status,
                            )
                        )

                if len(records) < max_result_rows:
                    records.append(
                        BatchRecord(
                            row_number=row_number,
                            dataset_label=dataset_label,
                            status=status,
                            eligibility=eligibility.status,
                            eligibility_detail=eligibility.detail,
                            prediction=prediction,
                            class_id=class_id,
                            rejection_reason=rejection_reason,
                        )
                    )

            total_records += len(chunk)
            row_offset += len(chunk)
    except pd.errors.ParserError as error:
        raise InvalidCsvError(f"The uploaded file is not readable as CSV: {error}") from error

    elapsed = time.perf_counter() - started
    legitimate_records = prediction_counts.get("legitimate", 0)
    return BatchSummary(
        file_name=file_name,
        total_records=total_records,
        mqtt_eligible_records=mqtt_eligible_records,
        classified_records=classified_records,
        rejected_records=rejected_records,
        not_eligible_records=not_eligible_records,
        error_records=error_records,
        prediction_counts=prediction_counts,
        ineligible_prediction_counts=ineligible_counts,
        legitimate_records=legitimate_records,
        suspicious_records=classified_records - legitimate_records,
        eligibility_counts=eligibility_counts,
        normalised_values=normalised_values,
        processing_seconds=round(elapsed, 3),
        records_per_second=round(total_records / elapsed, 1) if elapsed > 0 else 0.0,
        label_column=label_column,
        chunk_size=chunk_size,
        records=records,
        records_truncated=total_records > len(records),
        rejected=rejected,
        rejected_truncated=rejected_records + error_records > len(rejected),
    )


def _predict_chunk(artifacts: ModelArtifacts, frame: pd.DataFrame) -> list[_Outcome]:
    """Predict a chunk, keeping every failure attributable to its own row.

    The frozen encoder raises on the whole block when any single cell is outside
    the saved vocabulary, so a failing chunk is resolved in two stages: a
    vectorised vocabulary check names the offending rows without touching the
    pipeline, and only the rows it cannot explain are retried. That keeps a
    100k-row file with a few bad cells cheap, and a file where every row is bad
    free of pipeline calls entirely.
    """
    try:
        return _as_outcomes(artifacts, artifacts.pipeline.predict(frame))
    except Exception:
        pass

    unsupported, reasons = unsupported_rows(frame, artifacts)
    if not any(unsupported):
        return _predict_block(artifacts, frame)

    outcomes: list[_Outcome | None] = [
        _Outcome("rejected", reason=reason) if bad else None
        for bad, reason in zip(unsupported, reasons)
    ]
    clean = [position for position, bad in enumerate(unsupported) if not bad]
    if clean:
        resolved = _predict_block(artifacts, frame.iloc[clean])
        for position, outcome in zip(clean, resolved):
            outcomes[position] = outcome
    return [outcome or _Outcome("error", reason="Row could not be resolved") for outcome in outcomes]


def _predict_block(artifacts: ModelArtifacts, frame: pd.DataFrame) -> list[_Outcome]:
    """Predict a block, halving it until each failure belongs to a single row."""
    if len(frame) == 0:
        return []
    try:
        return _as_outcomes(artifacts, artifacts.pipeline.predict(frame))
    except Exception:
        pass

    if len(frame) == 1:
        try:
            prediction = artifacts.pipeline.predict(frame)[0]
            return _as_outcomes(artifacts, [prediction])
        except (ValueError, TypeError) as error:
            return [_Outcome("rejected", reason=_describe_rejection(error))]
        except Exception as error:
            return [_Outcome("error", reason=_describe_rejection(error))]

    middle = len(frame) // 2
    return _predict_block(artifacts, frame.iloc[:middle]) + _predict_block(
        artifacts, frame.iloc[middle:]
    )


def _as_outcomes(artifacts: ModelArtifacts, predictions: Any) -> list[_Outcome]:
    return [
        _Outcome("ok", class_name_for(artifacts, int(value)), int(value))
        for value in predictions
    ]


def _describe_rejection(error: Exception) -> str:
    message = str(error).strip()
    if not message:
        return type(error).__name__
    return message.splitlines()[0][:300]


def _label_value(labels: pd.Series, position: int) -> str | None:
    value: Any = labels.iloc[position]
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    return str(value)
