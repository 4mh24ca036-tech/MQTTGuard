"""
Unit tests for FeatureExtractor.

Tests cover error conditions, edge cases, and basic functionality.
Uses mocks to avoid requiring actual TShark installation or PCAP files.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pandas as pd
import pytest

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from feature_extractor import FeatureExtractor, ExtractionResult


class TestFeatureExtractorInit:
    """Test FeatureExtractor initialization."""

    def test_default_features(self):
        """Test that default features are loaded correctly."""
        extractor = FeatureExtractor()
        assert len(extractor.features) == 33
        assert extractor.features[0] == 'tcp.flags'
        assert extractor.features[-1] == 'mqtt.willtopic_len'
        assert extractor.decode_as is None

    def test_configured_decode_as(self):
        """Test that the optional decode-as mapping is retained."""
        extractor = FeatureExtractor(decode_as='tcp.port==1884,mqtt')
        assert extractor.decode_as == 'tcp.port==1884,mqtt'

    def test_load_features_from_json(self):
        """Test loading features from a JSON file."""
        # Use 33 features to match the requirement
        features = extractor = FeatureExtractor().features.copy()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(features, f)
            f.flush()
            f.close()  # Ensure file is closed before reading
            temp_path = Path(f.name)

        try:
            extractor = FeatureExtractor(features_json_path=temp_path)
            assert extractor.features == features
        finally:
            temp_path.unlink()

    def test_load_features_invalid_json(self):
        """Test that invalid JSON raises an error."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json")
            f.flush()
            f.close()  # Ensure file is closed
            temp_path = Path(f.name)

        try:
            with pytest.raises(ValueError):  # JSON parsing error, not FileNotFoundError
                FeatureExtractor(features_json_path=temp_path)
        finally:
            temp_path.unlink()

    def test_load_features_wrong_count(self):
        """Test that wrong number of features raises an error."""
        features = ['tcp.flags', 'tcp.len']  # Only 2 features, not 33
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(features, f)
            f.flush()
            temp_path = Path(f.name)

        try:
            with pytest.raises(ValueError, match="exactly 33 features"):
                FeatureExtractor(features_json_path=temp_path)
        finally:
            temp_path.unlink()


class TestTSharkVersion:
    """Test TShark version detection."""

    def test_get_tshark_version_success(self):
        """Test successful version detection."""
        extractor = FeatureExtractor()

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='TShark (Wireshark) 4.0.0\n',
                stderr='',
            )
            version = extractor._get_tshark_version()
            assert version == 'TShark (Wireshark) 4.0.0'
            mock_run.assert_called_once_with(
                ['tshark', '-v'],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

    def test_get_tshark_version_not_found(self):
        """Test TShark not found error."""
        extractor = FeatureExtractor()

        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError("tshark not found")

            with pytest.raises(RuntimeError, match="TShark not found"):
                extractor._get_tshark_version()

    def test_get_tshark_version_timeout(self):
        """Test TShark version check timeout."""
        extractor = FeatureExtractor()

        with patch('subprocess.run') as mock_run:
            from subprocess import TimeoutExpired
            mock_run.side_effect = TimeoutExpired('tshark -v', 10)

            with pytest.raises(RuntimeError, match="version check timed out"):
                extractor._get_tshark_version()

    def test_tshark_version_caching(self):
        """Test that version is cached after first call."""
        extractor = FeatureExtractor()

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout='TShark 4.0.0\n',
                stderr='',
            )

            # First call
            v1 = extractor.tshark_version
            # Second call should use cached value
            v2 = extractor.tshark_version

            assert v1 == v2 == 'TShark 4.0.0'
            assert mock_run.call_count == 1


class TestBuildTSharkCommand:
    """Test TShark command building."""

    def test_build_command_basic(self):
        """Test basic command building."""
        extractor = FeatureExtractor()
        pcap_path = Path('/tmp/test.pcap')

        cmd = extractor._build_tshark_command(pcap_path, 'mqtt')

        assert cmd[0] == 'tshark'
        assert '-r' in cmd
        assert str(pcap_path) in cmd
        assert '-Y' in cmd
        assert 'mqtt' in cmd
        assert '-d' not in cmd
        assert '-T' in cmd
        assert 'fields' in cmd

        # Check that all 33 features are present with -e flags
        feature_count = sum(1 for item in cmd if item == '-e')
        assert feature_count == 33

    def test_build_command_custom_filter(self):
        """Test command building with custom display filter."""
        extractor = FeatureExtractor()
        pcap_path = Path('/tmp/test.pcap')

        cmd = extractor._build_tshark_command(pcap_path, 'tcp.port == 1883')

        assert 'tcp.port == 1883' in cmd

    def test_build_command_with_decode_as(self):
        """Test decode-as is passed as a TShark option and value."""
        extractor = FeatureExtractor(decode_as='tcp.port==1884,mqtt')
        cmd = extractor._build_tshark_command(Path('/tmp/test.pcap'), 'mqtt')

        decode_as_index = cmd.index('-d')
        assert cmd[decode_as_index:decode_as_index + 2] == [
            '-d',
            'tcp.port==1884,mqtt',
        ]
        assert cmd[cmd.index('-Y') + 1] == 'mqtt'


class TestExtractPcapCli:
    """Test command-line decode-as option handling."""

    def test_decode_as_option_passed_to_extractor(self, tmp_path, monkeypatch):
        """Test CLI forwards the requested decode-as mapping."""
        import extract_pcap

        output_path = tmp_path / 'features.csv'
        extraction_result = ExtractionResult(
            input_file='capture.pcap',
            output_csv=str(output_path),
            record_count=0,
            tshark_version='TShark 4.0.0',
            extraction_time_seconds=0.1,
        )
        extractor = Mock()
        extractor.verify_tshark_installed.return_value = True
        extractor.extract_from_pcap.return_value = extraction_result
        constructor = Mock(return_value=extractor)
        monkeypatch.setattr(extract_pcap, 'FeatureExtractor', constructor)
        monkeypatch.setattr(
            sys,
            'argv',
            [
                'extract_pcap.py',
                'capture.pcap',
                str(output_path),
                '--decode-as',
                'tcp.port==1884,mqtt',
            ],
        )

        with pytest.raises(SystemExit) as exit_info:
            extract_pcap.main()

        assert exit_info.value.code == 0
        constructor.assert_called_once_with(
            tshark_path='tshark',
            features_json_path=None,
            decode_as='tcp.port==1884,mqtt',
        )


class TestParseTSharkOutput:
    """Test TShark output parsing."""

    def test_parse_empty_output(self):
        """Test parsing empty output."""
        extractor = FeatureExtractor()
        df = extractor._parse_tshark_output('')
        assert df.empty
        assert list(df.columns) == extractor.features

    def test_parse_valid_output(self):
        """Test parsing valid TShark output."""
        extractor = FeatureExtractor()

        # Create CSV output with all 33 columns
        header = ','.join(extractor.features)
        row1 = ','.join(['0x00000002'] * 33)
        row2 = ','.join(['0x00000012'] * 33)
        output = f"{header}\n{row1}\n{row2}\n"

        df = extractor._parse_tshark_output(output)

        assert len(df) == 2
        assert list(df.columns) == extractor.features

    def test_parse_wrong_column_count(self):
        """Test that wrong column count raises an error."""
        extractor = FeatureExtractor()

        # Output with only 32 columns instead of 33
        header = ','.join(extractor.features[:32])
        row = ','.join(['0'] * 32)
        output = f"{header}\n{row}\n"

        with pytest.raises(ValueError, match="Expected 33 columns, got 32"):
            extractor._parse_tshark_output(output)

    def test_parse_invalid_csv(self):
        """Test that invalid CSV raises an error."""
        extractor = FeatureExtractor()
        output = "not valid csv"

        with pytest.raises(ValueError, match="Expected 33 columns"):
            extractor._parse_tshark_output(output)


class TestValidateColumns:
    """Test column validation."""

    def test_validate_columns_correct(self):
        """Test validation with correct columns."""
        extractor = FeatureExtractor()
        df = pd.DataFrame(columns=extractor.features)
        errors = []
        warnings = []

        extractor._validate_columns(df, errors, warnings)

        assert len(errors) == 0
        assert len(warnings) == 0

    def test_validate_columns_missing(self):
        """Test validation with missing columns."""
        extractor = FeatureExtractor()
        df = pd.DataFrame(columns=extractor.features[:30])  # Missing 3 columns
        errors = []
        warnings = []

        extractor._validate_columns(df, errors, warnings)

        assert len(errors) > 0
        # Now reports count error first
        assert any('Expected 33 columns' in e for e in errors)

    def test_validate_columns_extra(self):
        """Test validation with extra columns (wrong count)."""
        extractor = FeatureExtractor()
        columns = extractor.features + ['extra_column']
        df = pd.DataFrame(columns=columns)
        errors = []
        warnings = []

        extractor._validate_columns(df, errors, warnings)

        # Extra columns cause count error
        assert len(errors) > 0
        assert any('Expected 33 columns' in e for e in errors)


class TestExtractFromPcap:
    """Test PCAP extraction."""

    def test_file_not_found(self):
        """Test that missing file raises an error."""
        extractor = FeatureExtractor()
        pcap_path = Path('/nonexistent/file.pcap')
        output_path = Path('/tmp/output.csv')

        with pytest.raises(FileNotFoundError):
            extractor.extract_from_pcap(pcap_path, output_path)

    def test_unexpected_extension_warning(self, caplog):
        """Test that unexpected file extension generates a warning."""
        extractor = FeatureExtractor()

        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            temp_path = Path(f.name)

        try:
            with patch.object(extractor, 'verify_tshark_installed'):
                with patch.object(extractor, '_build_tshark_command'):
                    with patch('subprocess.run') as mock_run:
                        mock_run.return_value = Mock(returncode=0, stdout='')

                        with patch.object(extractor, '_parse_tshark_output') as mock_parse:
                            mock_parse.return_value = pd.DataFrame(columns=extractor.features)

                            extractor.extract_from_pcap(temp_path, Path('/tmp/out.csv'))

                        assert 'Unexpected file extension' in caplog.text
        finally:
            temp_path.unlink()

    @patch.object(FeatureExtractor, 'verify_tshark_installed')
    @patch('subprocess.run')
    def test_tshark_execution_failure(self, mock_run, mock_verify):
        """Test that TShark execution failure is handled."""
        extractor = FeatureExtractor()

        with tempfile.NamedTemporaryFile(suffix='.pcap', delete=False) as f:
            temp_path = Path(f.name)

        try:
            mock_verify.return_value = None  # Skip version check
            mock_run.return_value = Mock(returncode=1, stderr='TShark error')

            with pytest.raises(RuntimeError, match="TShark failed"):
                extractor.extract_from_pcap(temp_path, Path('/tmp/out.csv'))
        finally:
            temp_path.unlink()


class TestExtractionResult:
    """Test ExtractionResult dataclass."""

    def test_extraction_result_creation(self):
        """Test creating an ExtractionResult."""
        result = ExtractionResult(
            input_file='test.pcap',
            output_csv='output.csv',
            record_count=100,
            tshark_version='TShark 4.0.0',
            extraction_time_seconds=5.5,
        )

        assert result.input_file == 'test.pcap'
        assert result.output_csv == 'output.csv'
        assert result.record_count == 100
        assert result.tshark_version == 'TShark 4.0.0'
        assert result.extraction_time_seconds == 5.5
        assert result.errors == []
        assert result.warnings == []

    def test_extraction_result_with_errors(self):
        """Test ExtractionResult with errors."""
        result = ExtractionResult(
            input_file='test.pcap',
            output_csv='output.csv',
            record_count=0,
            tshark_version='TShark 4.0.0',
            extraction_time_seconds=0.5,
            errors=['Error 1', 'Error 2'],
            warnings=['Warning 1'],
        )

        assert len(result.errors) == 2
        assert len(result.warnings) == 1
