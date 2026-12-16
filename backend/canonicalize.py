"""Map CSV text onto the categories the frozen model actually knows.

The saved vocabularies were built from the raw class CSVs, where an absent MQTT
field is an empty cell and pandas therefore reads a whole numeric column as
``float64``. The derived ``Data/FINAL_CSV/*.csv`` files were written *after*
``fillna(0)`` and after a float round trip, so the same values appear as text:

===========================  ==================  ======================
raw CSV cell                 FINAL_CSV cell      saved category
===========================  ==================  ======================
(empty)                      ``"0"``             ``0``      (int/float)
``31``                       ``"31.0"``          ``"31"``   (text)
(empty)                      ``"0.0"``           ``0``
===========================  ==================  ======================

Measured on ``test30_reduced.csv``: 98,225 ``"0"`` tokens in ``mqtt.conflags``
and 98,224 in ``mqtt.conack.flags``, while the raw files contain none. The
``"31.0"`` form is real too - the same file contains both ``"31"`` and
``"31.0"`` in ``mqtt.msg``, and the vocabulary holds ``"31"`` but not
``"31.0"``.

The rule is therefore narrow and auditable: **a text cell is rewritten only when
the saved vocabulary contains the exact category it denotes, and it is rewritten
into that category.** Values the model never saw are left untouched, so they are
still rejected with the frozen encoder's own message instead of being forced
through the model.

Nothing here reads, fits or writes model state: the vocabularies are inspected
read-only on the already-loaded pipeline.
"""

from __future__ import annotations

import numbers
import re
from dataclasses import dataclass
from typing import Any

import pandas as pd

from backend.model import ModelArtifacts

#: Text spellings that mean the numeric fill category written by ``fillna(0)``.
FILL_TOKENS = frozenset({"0", "0.0"})

#: Same shape as Python's ``float()`` for plain decimal text (no nan/inf/hex).
_DECIMAL = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")


def _strict_float(text: str) -> float | None:
    """Parse plain decimal text, refusing NaN, infinities and hex spellings."""
    return float(text) if _DECIMAL.match(text) else None


def _integer_text(number: float) -> str:
    """Render a float as the integer text the vocabulary would use, e.g. '31'."""
    return str(int(number)) if float(number).is_integer() else repr(number)


@dataclass(frozen=True)
class FeatureSchema:
    """Read-only view of one feature's saved category vocabulary."""

    name: str
    categories: tuple[Any, ...]
    strings: frozenset[str]
    numeric: frozenset[float]
    numeric_only: bool
    has_numeric_zero: bool


def feature_schemas(artifacts: ModelArtifacts) -> dict[str, FeatureSchema]:
    """Describe every model feature from the saved encoder vocabulary."""
    encoder = getattr(artifacts.pipeline, "named_steps", {}).get("preprocess")
    categories = getattr(encoder, "categories", None)
    if not isinstance(categories, dict):
        return {}

    schemas: dict[str, FeatureSchema] = {}
    for name in artifacts.features:
        values = tuple(categories.get(name, ()))
        strings = frozenset(value for value in values if isinstance(value, str))
        numeric = frozenset(
            float(value)
            for value in values
            if not isinstance(value, bool) and isinstance(value, (int, float))
        )
        schemas[name] = FeatureSchema(
            name=name,
            categories=values,
            strings=strings,
            numeric=numeric,
            numeric_only=bool(numeric) and not strings,
            has_numeric_zero=0.0 in numeric,
        )
    return schemas


def canonicalisable_features(artifacts: ModelArtifacts) -> frozenset[str]:
    """Features whose text cells can be mapped onto a saved category."""
    return frozenset(
        name
        for name, schema in feature_schemas(artifacts).items()
        if schema.strings or schema.numeric_only
    )


def text_features(artifacts: ModelArtifacts) -> frozenset[str]:
    """Features whose saved vocabulary holds text and must be read as text.

    A whole-file read keeps a mixed column as ``object`` and preserves long digit
    strings exactly, but a uniformly numeric chunk would be parsed as ``float64``
    and lose them (``3.635334530394444e+203`` is an unrecoverable 40-digit
    payload). Reading these features with ``dtype=str`` reproduces the training
    representation instead of guessing a number.
    """
    return frozenset(
        name for name, schema in feature_schemas(artifacts).items() if schema.strings
    )


def canonicalise_value(schema: FeatureSchema | None, value: Any) -> Any:
    """Return the saved category a cell denotes, or the cell unchanged."""
    if schema is None:
        return value
    if isinstance(value, numbers.Real) and not isinstance(value, bool):
        # A whole numeric column is a pandas inference artefact too: the raw file
        # stored text such as "30" and a uniformly numeric CSV chunk reads it back
        # as 30.0, which the text vocabulary does not contain.
        number = float(value)
        if number != number or not schema.strings or not number.is_integer():
            return value
        as_integer = str(int(number))
        return as_integer if as_integer in schema.strings else value
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text == "" or text in schema.strings:
        return value  # blank, or already an exact saved category

    number = _strict_float(text)
    if schema.numeric_only:
        if number is not None and number in schema.numeric:
            return number
        return value
    if text in FILL_TOKENS:
        return 0 if schema.has_numeric_zero else value
    if number is not None:
        as_integer = _integer_text(number)
        if as_integer in schema.strings:
            return as_integer
    return value


def canonicalise_text(feature: str, value: Any, artifacts: ModelArtifacts) -> Any:
    """Single-value convenience wrapper used by the tests and diagnostics."""
    return canonicalise_value(feature_schemas(artifacts).get(feature), value)


def canonicalise_frame(
    frame: pd.DataFrame, artifacts: ModelArtifacts
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Rewrite mappable text cells, reporting how many changed per feature."""
    schemas = feature_schemas(artifacts)
    normalised: dict[str, int] = {}
    if not schemas:
        return frame, normalised

    changed_any = False
    frame = frame.copy()
    for name in artifacts.features:
        schema = schemas.get(name)
        if schema is None or name not in frame.columns:
            continue
        series = frame[name]
        if not schema.strings and not schema.numeric_only:
            continue
        if series.dtype != object and not schema.strings:
            continue  # numeric column with a numeric vocabulary needs no change
        # canonicalise_value returns the very same object when it changes nothing,
        # so identity is an exact and cheap "was this rewritten" test.
        original = list(series)
        mapped = [canonicalise_value(schema, value) for value in original]
        replaced = sum(1 for old, new in zip(original, mapped) if old is not new)
        if replaced:
            frame[name] = pd.Series(mapped, index=series.index, dtype=object)
            normalised[name] = replaced
            changed_any = True
    if not changed_any:
        return frame, normalised
    return frame, normalised


def unsupported_rows(
    frame: pd.DataFrame, artifacts: ModelArtifacts
) -> tuple[list[bool], list[str | None]]:
    """Find rows the frozen encoder would refuse, without calling the pipeline.

    ``transform`` raises on the first feature that holds a value outside the saved
    vocabulary and reports up to three examples, so a caller that wants to keep
    every row attributable has to pay one pipeline call per row. This predicate
    answers the same question with vectorised membership tests, using the same
    feature order and the same message, so the expensive per-row path is only
    needed when this check cannot explain a failure.

    A blank cell is treated exactly as the encoder treats it: ``fillna(0)``.
    """
    schemas = feature_schemas(artifacts)
    if not schemas:
        return [False] * len(frame), [None] * len(frame)

    flags = [False] * len(frame)
    reasons: list[str | None] = [None] * len(frame)
    for name in artifacts.features:  # encoder order decides which message wins
        schema = schemas.get(name)
        if schema is None or name not in frame.columns:
            continue
        known = list(schema.categories)
        filled = frame[name].fillna(0)
        unseen = filled.isin(known).to_numpy() == False  # noqa: E712 - vectorised
        if not unseen.any():
            continue
        examples = filled[unseen].head(3).tolist()
        message = f"Unseen category in {name}: {examples!r}"
        # Positions, not labels: CSV chunks keep a cumulative index across the file.
        for position in range(len(unseen)):
            if unseen[position] and not flags[position]:
                flags[position] = True
                reasons[position] = message
    return flags, reasons
