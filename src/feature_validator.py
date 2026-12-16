"""
Feature Validator for MQTTGuard

Validates extracted features against the existing preprocessing pipeline
to ensure compatibility with the trained Random Forest model.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ValidationReport:
    """Report from feature validation."""
    input_file: str
    validation_time: str
    total_records: int
    valid_records: int
    incompatible_records: int
    missing_value_stats: dict[str, int] = field(default_factory=dict)
    unseen_category_stats: dict[str, list[str]] = field(default_factory=dict)
    column_errors: list[str] = field(default_factory=list)
    value_errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    is_compatible: bool = True


class FeatureValidator:
    """
    Validates extracted features against the preprocessing pipeline.

    This class checks that extracted features match the format expected
    by the FrozenCategoryEncoder and Random Forest model.
    """

    # The 33 features in the exact order expected by the model
    EXPECTED_FEATURES = [
        'tcp.flags',
        'tcp.time_delta',
        'tcp.len',
        'mqtt.conack.flags',
        'mqtt.conack.flags.reserved',
        'mqtt.conack.flags.sp',
        'mqtt.conack.val',
        'mqtt.conflag.cleansess',
        'mqtt.conflag.passwd',
        'mqtt.conflag.qos',
        'mqtt.conflag.reserved',
        'mqtt.conflag.retain',
        'mqtt.conflag.uname',
        'mqtt.conflag.willflag',
        'mqtt.conflags',
        'mqtt.dupflag',
        'mqtt.hdrflags',
        'mqtt.kalive',
        'mqtt.len',
        'mqtt.msg',
        'mqtt.msgid',
        'mqtt.msgtype',
        'mqtt.proto_len',
        'mqtt.protoname',
        'mqtt.qos',
        'mqtt.retain',
        'mqtt.sub.qos',
        'mqtt.suback.qos',
        'mqtt.ver',
        'mqtt.willmsg',
        'mqtt.willmsg_len',
        'mqtt.willtopic',
        'mqtt.willtopic_len',
    ]

    def __init__(
        self,
        model_dir: Optional[Path] = None,
        preprocessing_path: Optional[Path] = None,
        categories_path: Optional[Path] = None,
    ):
        """
        Initialize the feature validator.

        Args:
            model_dir: Path to model directory containing preprocessing artifacts.
                       If None, will not validate against category vocabularies.
            preprocessing_path: Path to preprocessing.py file.
            categories_path: Path to saved category vocabularies (if separate).
        """
        self.model_dir = Path(model_dir) if model_dir else None
        self.preprocessing_path = preprocessing_path
        self.categories_path = categories_path
        self.categories: Optional[dict[str, Any]] = None
        self.category_load_error: Optional[str] = None

        if self.model_dir or self.categories_path:
            self._load_categories()

    def _load_categories(self) -> None:
        """Load the category dictionary saved with the trained preprocessing."""
        try:
            if self.categories_path:
                path = Path(self.categories_path)
                with path.open('r', encoding='utf-8') as f:
                    categories = json.load(f)
            else:
                if self.model_dir is None:
                    raise ValueError("A model directory or categories file is required")
                path = self.model_dir / 'preprocessing.joblib'
                if not path.is_file():
                    raise FileNotFoundError(f"Preprocessing artifact not found: {path}")

                import joblib

                artifact = joblib.load(path)
                if not isinstance(artifact, dict) or 'categories' not in artifact:
                    raise ValueError(
                        "preprocessing.joblib must contain a 'categories' dictionary"
                    )
                categories = artifact['categories']

            if not isinstance(categories, dict):
                raise TypeError("Category vocabularies must be a feature-to-values dictionary")
            missing_features = set(self.EXPECTED_FEATURES) - set(categories)
            if missing_features:
                raise ValueError(
                    f"Category vocabularies are missing features: {sorted(missing_features)}"
                )

            self.categories = categories
            logger.info(f"Loaded category vocabularies from {path}")
        except Exception as error:
            self.categories = None
            self.category_load_error = str(error)
            logger.error("Could not load model category vocabularies: %s", error)

    def validate(
        self,
        df: pd.DataFrame,
        input_file: str = "unknown",
    ) -> ValidationReport:
        """
        Validate a DataFrame of extracted features.

        Args:
            df: DataFrame with extracted features.
            input_file: Name of input file for reporting.

        Returns:
            ValidationReport with detailed validation results.
        """
        report = ValidationReport(
            input_file=input_file,
            validation_time=datetime.now().isoformat(),
            total_records=len(df),
            valid_records=0,
            incompatible_records=0,
        )

        if df.empty:
            report.warnings.append("Empty DataFrame provided")
            logger.warning("Empty DataFrame provided for validation")
            # Still validate columns even if empty
            self._validate_columns(df, report)
            self._report_category_load_failure(report)
            if report.column_errors or (
                (self.model_dir is not None or self.categories_path is not None)
                and self.categories is None
            ):
                report.is_compatible = False
            return report

        # Validate columns
        self._validate_columns(df, report)

        if report.column_errors:
            report.is_compatible = False
            return report

        # Validate values
        self._validate_values(df, report)

        # Check for unseen categories if categories are available
        self._report_category_load_failure(report)
        if self.categories is not None:
            self._validate_categories(df, report)

        # Determine compatibility
        category_validation_unavailable = (
            (self.model_dir is not None or self.categories_path is not None)
            and self.categories is None
        )
        report.valid_records = (
            0 if category_validation_unavailable
            else report.total_records - report.incompatible_records
        )
        report.is_compatible = (
            len(report.column_errors) == 0
            and len(report.value_errors) == 0
            and report.incompatible_records == 0
            and not category_validation_unavailable
        )

        return report

    def _report_category_load_failure(self, report: ValidationReport) -> None:
        """Make unavailable model vocabularies visible instead of implying compatibility."""
        if (
            (self.model_dir is not None or self.categories_path is not None)
            and self.categories is None
        ):
            error = (
                "Model category vocabularies could not be loaded; "
                "model compatibility was not verified"
            )
            if error not in report.value_errors:
                report.value_errors.append(error)
            if self.category_load_error:
                report.warnings.append(self.category_load_error)

    def _validate_columns(self, df: pd.DataFrame, report: ValidationReport) -> None:
        """Validate that DataFrame has the expected columns in the correct order."""
        # Check for missing columns first
        missing = set(self.EXPECTED_FEATURES) - set(df.columns)
        if missing:
            error = f"Missing columns: {sorted(missing)}"
            report.column_errors.append(error)
            logger.error(error)

        # Check column count (only if no missing columns)
        if not missing and len(df.columns) != len(self.EXPECTED_FEATURES):
            error = (
                f"Expected {len(self.EXPECTED_FEATURES)} columns, "
                f"got {len(df.columns)}"
            )
            report.column_errors.append(error)
            logger.error(error)

        # Check for unexpected columns (only if no missing columns and correct count)
        if not missing and len(df.columns) == len(self.EXPECTED_FEATURES):
            extra = set(df.columns) - set(self.EXPECTED_FEATURES)
            if extra:
                warning = f"Unexpected columns: {sorted(extra)}"
                report.warnings.append(warning)
                logger.warning(warning)

        # Check column ordering
        if list(df.columns) != self.EXPECTED_FEATURES:
            warning = "Column order does not match expected order"
            report.warnings.append(warning)
            logger.warning(warning)

    def _validate_values(self, df: pd.DataFrame, report: ValidationReport) -> None:
        """Validate values in the DataFrame."""
        # Check for completely empty rows
        empty_rows = df.isnull().all(axis=1)
        if empty_rows.any():
            count = empty_rows.sum()
            report.incompatible_records += count
            error = f"{count} rows are completely empty"
            report.value_errors.append(error)
            logger.error(error)

        # Count missing values per column
        for col in df.columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                report.missing_value_stats[col] = int(missing_count)

        # Check for obviously invalid numeric ranges
        # These are sanity checks, not exhaustive validation
        numeric_checks = {
            'tcp.len': (0, 65535),  # TCP payload length
            'mqtt.msgtype': (1, 15),  # MQTT message type
            'mqtt.qos': (0, 2),  # QoS level
            'mqtt.ver': (3, 5),  # Protocol version
            'mqtt.kalive': (0, 65535),  # Keep alive (16-bit)
        }

        for col, (min_val, max_val) in numeric_checks.items():
            if col in df.columns:
                # Try to convert to numeric, ignoring errors
                try:
                    numeric_vals = pd.to_numeric(df[col], errors='coerce')
                    # Check for values outside valid range
                    out_of_range = (
                        (numeric_vals < min_val) | (numeric_vals > max_val)
                    ) & numeric_vals.notna()
                    if out_of_range.any():
                        count = out_of_range.sum()
                        warning = (
                            f"{col}: {count} values outside valid range "
                            f"[{min_val}, {max_val}]"
                        )
                        report.warnings.append(warning)
                        logger.warning(warning)
                except Exception:
                    # If conversion fails, skip this check
                    pass

    def _validate_categories(self, df: pd.DataFrame, report: ValidationReport) -> None:
        """
        Check for unseen categorical values.

        This requires the category vocabularies from the preprocessing pipeline.
        """
        if self.categories is None:
            return

        incompatible_rows = set()
        empty_rows = set(np.flatnonzero(df.isna().all(axis=1)))
        for col in df.columns:
            if col not in self.categories:
                continue

            values = df[col]
            if isinstance(values.dtype, pd.CategoricalDtype):
                values = values.astype(object)
            values = values.fillna(0)
            try:
                codes = pd.Categorical(values, categories=self.categories[col]).codes
            except (TypeError, ValueError) as error:
                incompatible_rows.update(range(len(df)))
                message = f"Could not validate categories in {col}: {error}"
                report.value_errors.append(message)
                logger.error(message)
                continue

            unseen_mask = codes < 0
            if unseen_mask.any():
                unseen = sorted({str(value) for value in values.iloc[np.flatnonzero(unseen_mask)]})
                report.unseen_category_stats[col] = unseen
                error = (
                    f"Unseen categories in {col}: {unseen}. "
                    "These will cause encoding errors."
                )
                report.value_errors.append(error)
                logger.error(error)
                incompatible_rows.update(np.flatnonzero(unseen_mask))

        report.incompatible_records = len(empty_rows | incompatible_rows)

    def generate_summary(self, report: ValidationReport) -> str:
        """
        Generate a human-readable validation summary.

        Args:
            report: ValidationReport to summarize.

        Returns:
            Formatted summary string.
        """
        lines = [
            "=" * 60,
            "FEATURE VALIDATION REPORT",
            "=" * 60,
            f"Input file: {report.input_file}",
            f"Validation time: {report.validation_time}",
            f"Total records: {report.total_records}",
            f"Valid records: {report.valid_records}",
            f"Incompatible records: {report.incompatible_records}",
            f"Compatible: {report.is_compatible}",
            "",
        ]

        if report.column_errors:
            lines.append("COLUMN ERRORS:")
            for error in report.column_errors:
                lines.append(f"  - {error}")
            lines.append("")

        if report.value_errors:
            lines.append("VALUE ERRORS:")
            for error in report.value_errors:
                lines.append(f"  - {error}")
            lines.append("")

        if report.warnings:
            lines.append("WARNINGS:")
            for warning in report.warnings:
                lines.append(f"  - {warning}")
            lines.append("")

        if report.missing_value_stats:
            lines.append("MISSING VALUE STATISTICS:")
            for col, count in report.missing_value_stats.items():
                lines.append(f"  - {col}: {count} missing values")
            lines.append("")

        if report.unseen_category_stats:
            lines.append("UNSEEN CATEGORY STATISTICS:")
            for col, values in report.unseen_category_stats.items():
                lines.append(f"  - {col}: {values}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def save_report(self, report: ValidationReport, output_path: Path) -> None:
        """
        Save validation report to a JSON file.

        Args:
            report: ValidationReport to save.
            output_path: Path where report will be saved.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        report_dict = {
            'input_file': report.input_file,
            'validation_time': report.validation_time,
            'total_records': report.total_records,
            'valid_records': report.valid_records,
            'incompatible_records': report.incompatible_records,
            'missing_value_stats': report.missing_value_stats,
            'unseen_category_stats': report.unseen_category_stats,
            'column_errors': report.column_errors,
            'value_errors': report.value_errors,
            'warnings': report.warnings,
            'is_compatible': report.is_compatible,
        }

        with output_path.open('w', encoding='utf-8') as f:
            json.dump(report_dict, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved validation report to {output_path}")
