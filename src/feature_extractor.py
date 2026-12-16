"""
Feature Extraction Engine for MQTTGuard

Extracts the exact 33 TCP/MQTT features from PCAP/PCAPNG files using TShark.
Preserves compatibility with the existing MQTTset preprocessing pipeline.
"""

import json
import logging
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of feature extraction from a PCAP file."""
    input_file: str
    output_csv: str
    record_count: int
    tshark_version: str
    extraction_time_seconds: float
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class FeatureExtractor:
    """
    Extracts 33 TCP/MQTT features from PCAP files using TShark.

    This class provides a robust interface to TShark's field extraction
    capabilities, ensuring output format compatibility with the existing
    MQTTset preprocessing pipeline.
    """

    # The 33 features in the exact order expected by the model
    DEFAULT_FEATURES = [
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
        tshark_path: str = 'tshark',
        features_json_path: Optional[Path] = None,
        decode_as: Optional[str] = None,
    ):
        """
        Initialize the feature extractor.

        Args:
            tshark_path: Path to TShark executable. Defaults to 'tshark' (uses PATH).
            features_json_path: Path to features.json. If None, uses default features.
            decode_as: Optional TShark decode-as mapping, e.g. 'tcp.port==1884,mqtt'.
        """
        self.tshark_path = tshark_path
        self.features = self._load_features(features_json_path)
        self.decode_as = decode_as
        self._tshark_version: Optional[str] = None

    def _load_features(self, features_json_path: Optional[Path]) -> list[str]:
        """Load feature list from JSON or use defaults."""
        if features_json_path is not None:
            path = Path(features_json_path)
            if not path.exists():
                raise FileNotFoundError(f"Features JSON not found: {path}")
            with path.open('r', encoding='utf-8') as f:
                features = json.load(f)
            if not isinstance(features, list) or len(features) != 33:
                raise ValueError(
                    f"Features JSON must contain exactly 33 features, got {len(features)}"
                )
            logger.info(f"Loaded {len(features)} features from {path}")
            return features
        logger.info(f"Using default {len(self.DEFAULT_FEATURES)} features")
        return self.DEFAULT_FEATURES.copy()

    @property
    def tshark_version(self) -> str:
        """Get TShark version, caching the result."""
        if self._tshark_version is None:
            self._tshark_version = self._get_tshark_version()
        return self._tshark_version

    def _get_tshark_version(self) -> str:
        """Query TShark for its version string."""
        try:
            result = subprocess.run(
                [self.tshark_path, '-v'],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"TShark version check failed with code {result.returncode}: "
                    f"{result.stderr}"
                )
            # Extract version from first line
            version_line = result.stdout.split('\n')[0]
            return version_line.strip()
        except FileNotFoundError as e:
            raise RuntimeError(
                f"TShark not found at '{self.tshark_path}'. "
                "Please install Wireshark/TShark or provide the correct path."
            ) from e
        except subprocess.TimeoutExpired:
            raise RuntimeError("TShark version check timed out")

    def verify_tshark_installed(self) -> bool:
        """
        Verify that TShark is installed and accessible.

        Returns:
            True if TShark is installed and working.

        Raises:
            RuntimeError: If TShark is not installed or not working.
        """
        try:
            version = self.tshark_version
            logger.info(f"TShark version: {version}")
            return True
        except RuntimeError as e:
            logger.error(str(e))
            raise

    def extract_from_pcap(
        self,
        pcap_path: Path,
        output_csv_path: Path,
        display_filter: str = 'mqtt',
    ) -> ExtractionResult:
        """
        Extract features from a PCAP/PCAPNG file.

        Args:
            pcap_path: Path to input PCAP or PCAPNG file.
            output_csv_path: Path where output CSV will be written.
            display_filter: TShark display filter. Defaults to 'mqtt'.

        Returns:
            ExtractionResult with details about the extraction.

        Raises:
            FileNotFoundError: If input PCAP file does not exist.
            RuntimeError: If TShark execution fails.
        """
        pcap_path = Path(pcap_path)
        output_csv_path = Path(output_csv_path)

        # Validate input file
        if not pcap_path.exists():
            raise FileNotFoundError(f"PCAP file not found: {pcap_path}")
        if pcap_path.suffix.lower() not in {'.pcap', '.pcapng', '.cap'}:
            logger.warning(
                f"Unexpected file extension: {pcap_path.suffix}. "
                "Expected .pcap, .pcapng, or .cap"
            )

        # Ensure output directory exists
        output_csv_path.parent.mkdir(parents=True, exist_ok=True)

        start_time = datetime.now()
        errors = []
        warnings = []

        try:
            # Verify TShark is installed
            self.verify_tshark_installed()

            # Build TShark command
            cmd = self._build_tshark_command(pcap_path, display_filter)

            logger.info(f"Extracting features from {pcap_path}")
            logger.debug(f"TShark command: {' '.join(cmd)}")

            # Execute TShark
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=None,  # No timeout for large files
                check=False,
            )

            if result.returncode != 0:
                error_msg = (
                    f"TShark failed with return code {result.returncode}\n"
                    f"stderr: {result.stderr}"
                )
                logger.error(error_msg)
                errors.append(error_msg)
                raise RuntimeError(error_msg)

            # Parse output
            df = self._parse_tshark_output(result.stdout)

            if df.empty:
                warnings.append("No MQTT packets found in PCAP file")
                logger.warning("No MQTT packets found in PCAP file")
            else:
                logger.info(f"Extracted {len(df)} feature records")

            # Validate columns
            self._validate_columns(df, errors, warnings)

            # Write to CSV
            df.to_csv(output_csv_path, index=False)
            logger.info(f"Saved extracted features to {output_csv_path}")

        except subprocess.TimeoutExpired:
            error_msg = "TShark execution timed out"
            logger.error(error_msg)
            errors.append(error_msg)
            raise RuntimeError(error_msg)
        except Exception as e:
            error_msg = f"Extraction failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            errors.append(error_msg)
            raise

        elapsed = (datetime.now() - start_time).total_seconds()

        return ExtractionResult(
            input_file=str(pcap_path),
            output_csv=str(output_csv_path),
            record_count=len(df) if 'df' in locals() else 0,
            tshark_version=self.tshark_version,
            extraction_time_seconds=elapsed,
            errors=errors,
            warnings=warnings,
        )

    def _build_tshark_command(self, pcap_path: Path, display_filter: str) -> list[str]:
        """Build the TShark command line argument list."""
        cmd = [
            self.tshark_path,
            '-r', str(pcap_path),  # Input file
        ]

        if self.decode_as is not None:
            cmd.extend(['-d', self.decode_as])

        cmd.extend([
            '-Y', display_filter,  # Display filter
            '-T', 'fields',  # Output format
            '-E', 'header=y',  # Include header row
            '-E', 'separator=,',  # CSV separator
            '-E', 'quote=d',  # Quote fields with double quotes
        ])

        # Add each field to extract
        for feature in self.features:
            cmd.extend(['-e', feature])

        return cmd

    def _parse_tshark_output(self, output: str) -> pd.DataFrame:
        """
        Parse TShark tabular output into a pandas DataFrame.

        Args:
            output: TShark stdout with tabular field output.

        Returns:
            DataFrame with the 33 feature columns.

        Raises:
            ValueError: If output cannot be parsed or has wrong column count.
        """
        if not output.strip():
            return pd.DataFrame(columns=self.features)

        # TShark outputs tab-separated values by default
        # We specified separator=, so it's CSV format
        try:
            df = pd.read_csv(
                pd.io.common.StringIO(output),
                dtype=str,  # Keep everything as string initially
                na_values=[],  # Don't interpret empty strings as NaN
                keep_default_na=False,  # Preserve empty strings
            )
        except Exception as e:
            raise ValueError(f"Failed to parse TShark output: {e}") from e

        # Validate column count
        if len(df.columns) != len(self.features):
            raise ValueError(
                f"Expected {len(self.features)} columns, got {len(df.columns)}. "
                f"Columns: {list(df.columns)}"
            )

        # Rename columns to match expected feature names
        # TShark might return different names than requested
        # We assume the order is correct based on our -e arguments
        df.columns = self.features

        return df

    def _validate_columns(
        self,
        df: pd.DataFrame,
        errors: list[str],
        warnings: list[str],
    ) -> None:
        """
        Validate that the DataFrame has the expected columns.

        Args:
            df: DataFrame to validate.
            errors: List to append error messages to.
            warnings: List to append warning messages to.
        """
        # Check column count first
        if len(df.columns) != len(self.features):
            error_msg = f"Expected {len(self.features)} columns, got {len(df.columns)}"
            errors.append(error_msg)
            logger.error(error_msg)
            return  # Don't proceed if count is wrong

        # Check for missing columns
        missing = set(self.features) - set(df.columns)
        if missing:
            error_msg = f"Missing columns: {sorted(missing)}"
            errors.append(error_msg)
            logger.error(error_msg)
            return  # Don't proceed if columns are missing

        # Check for extra columns
        extra = set(df.columns) - set(self.features)
        if extra:
            warning_msg = f"Unexpected columns (will be ignored): {sorted(extra)}"
            warnings.append(warning_msg)
            logger.warning(warning_msg)

        # Check column ordering
        if list(df.columns) != self.features:
            warning_msg = "Column order does not match expected order"
            warnings.append(warning_msg)
            logger.warning(warning_msg)
