"""
Unit tests for FeatureValidator.

Tests cover validation logic, category checking, and report generation.
Uses mocks to avoid requiring actual model artifacts.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import joblib

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from feature_validator import FeatureValidator, ValidationReport


class TestFeatureValidatorInit:
    """Test FeatureValidator initialization."""

    def test_init_without_model_dir(self):
        """Test initialization without model directory."""
        validator = FeatureValidator()
        assert validator.model_dir is None
        assert validator.categories is None

    def test_init_with_model_dir_no_categories(self):
        """Test initialization with model dir but no categories file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_dir = Path(tmpdir)
            validator = FeatureValidator(model_dir=model_dir)
            assert validator.model_dir == model_dir
            assert validator.categories is None

    def test_load_categories_from_saved_preprocessing_dictionary(self):
        """Load the category mapping from the artifact's actual dictionary layout."""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_dir = Path(tmpdir)
            categories = {
                feature: pd.Categorical([0]).categories
                for feature in FeatureValidator.EXPECTED_FEATURES
            }
            joblib.dump({'categories': categories}, model_dir / 'preprocessing.joblib')

            validator = FeatureValidator(model_dir=model_dir)

            assert validator.categories is not None
            assert len(validator.categories) == 33
            assert validator.category_load_error is None

    def test_missing_saved_categories_fail_closed(self):
        """Do not report model compatibility when requested vocabularies are unavailable."""
        with tempfile.TemporaryDirectory() as tmpdir:
            validator = FeatureValidator(model_dir=Path(tmpdir))
            df = pd.DataFrame([[0] * 33], columns=validator.EXPECTED_FEATURES)

            report = validator.validate(df)

            assert report.is_compatible is False
            assert report.valid_records == 0
            assert any('could not be loaded' in error for error in report.value_errors)

    def test_empty_data_does_not_hide_missing_saved_categories(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            validator = FeatureValidator(model_dir=Path(tmpdir))
            df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)

            report = validator.validate(df)

            assert report.is_compatible is False
            assert any('could not be loaded' in error for error in report.value_errors)


class TestValidateColumns:
    """Test column validation."""

    def test_validate_columns_correct(self):
        """Test validation with correct columns."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_columns(df, report)

        assert len(report.column_errors) == 0
        assert len(report.warnings) == 0

    def test_validate_columns_wrong_count(self):
        """Test validation with wrong column count."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES[:30])
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_columns(df, report)

        assert len(report.column_errors) > 0
        # Reports missing columns first
        assert any('Missing columns' in e for e in report.column_errors)

    def test_validate_columns_missing_columns(self):
        """Test validation with missing columns."""
        validator = FeatureValidator()
        missing = validator.EXPECTED_FEATURES[5]
        columns = [c for c in validator.EXPECTED_FEATURES if c != missing]
        df = pd.DataFrame(columns=columns)
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_columns(df, report)

        assert len(report.column_errors) > 0
        assert any('Missing columns' in e for e in report.column_errors)

    def test_validate_columns_extra_columns(self):
        """Test validation with extra columns."""
        validator = FeatureValidator()
        columns = validator.EXPECTED_FEATURES + ['extra_col']
        df = pd.DataFrame(columns=columns)
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_columns(df, report)

        # Extra columns generate a warning, not an error (count is wrong though)
        assert len(report.column_errors) > 0  # Column count is wrong
        assert len(report.warnings) > 0

    def test_validate_columns_wrong_order(self):
        """Test validation with wrong column order."""
        validator = FeatureValidator()
        columns = list(reversed(validator.EXPECTED_FEATURES))
        df = pd.DataFrame(columns=columns)
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_columns(df, report)

        assert len(report.column_errors) == 0
        assert len(report.warnings) > 0
        assert any('Column order' in w for w in report.warnings)


class TestValidateValues:
    """Test value validation."""

    def test_validate_values_empty_dataframe(self):
        """Test validation with empty DataFrame."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=0,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_values(df, report)

        assert report.incompatible_records == 0

    def test_validate_values_empty_rows(self):
        """Test validation with completely empty rows."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = [None] * 33
        df.loc[1] = [''] * 33
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=2,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_values(df, report)

        assert report.incompatible_records > 0
        assert any('completely empty' in e for e in report.value_errors)

    def test_validate_values_missing_stats(self):
        """Test missing value statistics."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['0x00000002'] * 33
        df.loc[1] = ['0x00000012'] * 33
        df.loc[1, 'tcp.flags'] = None  # One missing value
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=2,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_values(df, report)

        assert 'tcp.flags' in report.missing_value_stats
        assert report.missing_value_stats['tcp.flags'] == 1

    def test_validate_values_out_of_range(self):
        """Test out-of-range value detection."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['0'] * 33
        df.loc[0, 'mqtt.msgtype'] = '99'  # Invalid: should be 1-15
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=1,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_values(df, report)

        assert len(report.warnings) > 0
        assert any('mqtt.msgtype' in w and 'outside valid range' in w for w in report.warnings)


class TestValidateCategories:
    """Test category validation."""

    def test_validate_categories_no_vocabularies(self):
        """Test that validation is skipped without vocabularies."""
        validator = FeatureValidator()  # No categories loaded
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['unknown_value'] * 33
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=1,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_categories(df, report)

        assert len(report.unseen_category_stats) == 0

    def test_validate_categories_with_vocabularies(self):
        """Test category validation with vocabularies."""
        validator = FeatureValidator()
        validator.categories = {
            'mqtt.protoname': ['MQTT'],
            'mqtt.ver': ['4', '5'],
        }

        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['0'] * 33
        df.loc[0, 'mqtt.protoname'] = 'MQTT'
        df.loc[1] = ['0'] * 33
        df.loc[1, 'mqtt.protoname'] = 'MQIsdp'  # Unseen

        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=2,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_categories(df, report)

        assert 'mqtt.protoname' in report.unseen_category_stats
        assert 'MQIsdp' in report.unseen_category_stats['mqtt.protoname']
        assert len(report.value_errors) > 0

    def test_validate_categories_all_seen(self):
        """Test validation when all categories are seen."""
        validator = FeatureValidator()
        validator.categories = {
            'mqtt.protoname': ['MQTT', 'MQIsdp'],
        }

        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['0'] * 33
        df.loc[0, 'mqtt.protoname'] = 'MQTT'
        df.loc[1] = ['0'] * 33
        df.loc[1, 'mqtt.protoname'] = 'MQIsdp'

        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=2,
            valid_records=0,
            incompatible_records=0,
        )

        validator._validate_categories(df, report)

        assert len(report.unseen_category_stats) == 0

    def test_validate_matches_encoder_fillna_and_counts_rejected_rows(self):
        """Use FrozenCategoryEncoder's exact category coding and missing-value fill."""
        validator = FeatureValidator()
        validator.categories = {'tcp.flags': [0, '0x00000018']}
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = [0] * 33
        df.loc[1] = [0] * 33
        df.loc[2] = [0] * 33
        df['tcp.flags'] = pd.Series([0, None, '0x0018'], dtype=object)

        report = validator.validate(df)

        assert report.unseen_category_stats['tcp.flags'] == ['0x0018']
        assert report.incompatible_records == 1
        assert report.valid_records == 2
        assert report.is_compatible is False


class TestValidate:
    """Test full validation workflow."""

    def test_validate_empty_dataframe(self):
        """Test validation of empty DataFrame."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)

        report = validator.validate(df, input_file='test.csv')

        assert report.total_records == 0
        assert report.valid_records == 0
        assert report.is_compatible is True
        assert len(report.warnings) > 0  # Should warn about empty DF

    def test_validate_successful(self):
        """Test successful validation."""
        validator = FeatureValidator()
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES)
        df.loc[0] = ['0x00000002'] * 33
        df.loc[1] = ['0x00000012'] * 33

        report = validator.validate(df, input_file='test.csv')

        assert report.total_records == 2
        assert report.valid_records == 2
        assert report.incompatible_records == 0
        assert report.is_compatible is True

    def test_validate_with_errors(self):
        """Test validation with errors."""
        validator = FeatureValidator()
        # Wrong column count
        df = pd.DataFrame(columns=validator.EXPECTED_FEATURES[:30])

        report = validator.validate(df, input_file='test.csv')

        assert report.is_compatible is False
        assert len(report.column_errors) > 0


class TestGenerateSummary:
    """Test summary generation."""

    def test_generate_summary(self):
        """Test summary generation."""
        validator = FeatureValidator()
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01T00:00:00',
            total_records=100,
            valid_records=95,
            incompatible_records=5,
            missing_value_stats={'tcp.flags': 10},
            unseen_category_stats={'mqtt.protoname': ['MQIsdp']},
            column_errors=['Missing columns'],
            value_errors=['Invalid value'],
            warnings=['Warning message'],
            is_compatible=False,
        )

        summary = validator.generate_summary(report)

        assert 'FEATURE VALIDATION REPORT' in summary
        assert 'test.csv' in summary
        assert 'Total records: 100' in summary
        assert 'Valid records: 95' in summary
        assert 'Incompatible records: 5' in summary
        assert 'Compatible: False' in summary
        assert 'COLUMN ERRORS' in summary
        assert 'VALUE ERRORS' in summary
        assert 'WARNINGS' in summary
        assert 'MISSING VALUE STATISTICS' in summary
        assert 'UNSEEN CATEGORY STATISTICS' in summary


class TestSaveReport:
    """Test report saving."""

    def test_save_report(self):
        """Test saving report to JSON."""
        validator = FeatureValidator()
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01T00:00:00',
            total_records=100,
            valid_records=95,
            incompatible_records=5,
            is_compatible=False,
        )

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = Path(f.name)

        try:
            validator.save_report(report, temp_path)

            assert temp_path.exists()

            with temp_path.open('r') as f:
                data = json.load(f)

            assert data['input_file'] == 'test.csv'
            assert data['total_records'] == 100
            assert data['valid_records'] == 95
            assert data['is_compatible'] is False
        finally:
            temp_path.unlink()


class TestValidationReport:
    """Test ValidationReport dataclass."""

    def test_validation_report_creation(self):
        """Test creating a ValidationReport."""
        report = ValidationReport(
            input_file='test.csv',
            validation_time='2024-01-01',
            total_records=100,
            valid_records=95,
            incompatible_records=5,
        )

        assert report.input_file == 'test.csv'
        assert report.validation_time == '2024-01-01'
        assert report.total_records == 100
        assert report.valid_records == 95
        assert report.incompatible_records == 5
        assert report.is_compatible is True  # Default
        assert report.missing_value_stats == {}
        assert report.unseen_category_stats == {}
