"""Load the saved model artifacts and prepare one feature row for prediction."""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


MODEL_DIR = (
    Path(__file__).resolve().parents[1]
    / "models"
    / "rf_baseline_seed7"
    / "20261015_151127"
)


@dataclass
class ModelArtifacts:
    """The already-trained classifier and the metadata needed to use it."""

    pipeline: Any
    features: list[str]
    label_mapping: dict[str, int]


class InvalidFeaturesError(ValueError):
    """Raised when an incoming feature object does not match the model contract."""


def load_artifacts() -> ModelArtifacts:
    """Load, but never train or modify, the existing serialized model."""
    if not MODEL_DIR.is_dir():
        raise FileNotFoundError(f"Model artifact directory not found: {MODEL_DIR}")

    # The pickle refers to FrozenCategoryEncoder in preprocessing.py.
    model_dir = str(MODEL_DIR)
    if model_dir not in sys.path:
        sys.path.insert(0, model_dir)

    import joblib

    with (MODEL_DIR / "features.json").open(encoding="utf-8") as file:
        features = json.load(file)
    with (MODEL_DIR / "label_mapping.json").open(encoding="utf-8") as file:
        label_mapping = json.load(file)
    pipeline = joblib.load(MODEL_DIR / "frozen_pipeline.joblib")

    if (
        not isinstance(features, list)
        or not features
        or any(not isinstance(name, str) or not name for name in features)
        or len(set(features)) != len(features)
    ):
        raise ValueError("features.json must contain unique, non-empty feature names")
    if (
        not isinstance(label_mapping, dict)
        or any(
            not isinstance(name, str) or type(class_id) is not int
            for name, class_id in label_mapping.items()
        )
    ):
        raise ValueError("label_mapping.json must map class names to integer IDs")
    if not callable(getattr(pipeline, "predict", None)):
        raise TypeError("The saved model does not provide a predict method")

    return ModelArtifacts(pipeline, features, label_mapping)


def class_name_for(artifacts: ModelArtifacts, class_id: int) -> str:
    """Return the class name recorded for an ID in label_mapping.json."""
    for name, value in artifacts.label_mapping.items():
        if value == class_id:
            return name
    raise RuntimeError("The model returned a class ID absent from label_mapping.json")


def predict_class(artifacts: ModelArtifacts, feature_values: dict[str, Any]) -> tuple[str, int]:
    """Return the class name and ID predicted for a validated feature object."""
    missing = [name for name in artifacts.features if name not in feature_values]
    if missing:
        raise InvalidFeaturesError(f"Missing required features: {', '.join(missing)}")

    for name in artifacts.features:
        value = feature_values[name]
        if value is not None and type(value) not in (str, int, float, bool):
            raise InvalidFeaturesError(
                f"Feature {name!r} must be a string, number, boolean, or null"
            )
        if type(value) is float and not math.isfinite(value):
            raise InvalidFeaturesError(f"Feature {name!r} must be finite")

    # Extra request fields are ignored, as they are by the saved preprocessing.
    row = {name: feature_values[name] for name in artifacts.features}

    import pandas as pd

    prediction = artifacts.pipeline.predict(pd.DataFrame([row]))
    if len(prediction) != 1:
        raise RuntimeError("The model returned an unexpected number of predictions")

    class_id = prediction[0]
    if type(class_id) is not int:
        try:
            class_id = class_id.item()
        except AttributeError:
            pass
    if type(class_id) is not int:
        raise RuntimeError("The model returned an invalid class ID")

    class_names = {value: key for key, value in artifacts.label_mapping.items()}
    if class_id not in class_names:
        raise RuntimeError("The model returned a class ID absent from label_mapping.json")
    return class_names[class_id], class_id
