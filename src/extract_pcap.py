"""
Main script for extracting features from PCAP files.

This script provides a command-line interface for extracting the 33
TCP/MQTT features from PCAP/PCAPNG files and validating them against
the preprocessing pipeline.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from feature_extractor import FeatureExtractor, ExtractionResult
from feature_validator import FeatureValidator, ValidationReport

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point for PCAP feature extraction."""
    parser = argparse.ArgumentParser(
        description='Extract TCP/MQTT features from PCAP files for MQTTGuard',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract features from a PCAP file
  python extract_pcap.py input.pcap output.csv

  # Decode MQTT on a non-standard TCP port
  python extract_pcap.py input.pcap output.csv --decode-as tcp.port==1884,mqtt

  # Use custom TShark path
  python extract_pcap.py input.pcap output.csv --tshark /usr/local/bin/tshark

  # Validate against model preprocessing
  python extract_pcap.py input.pcap output.csv --model-dir ../models/rf_baseline_seed7/20261015_151127

  # Generate validation report
  python extract_pcap.py input.pcap output.csv --model-dir ../models/rf_baseline_seed7/20261015_151127 --report validation_report.json
        """,
    )

    parser.add_argument(
        'input_pcap',
        type=Path,
        help='Input PCAP or PCAPNG file',
    )

    parser.add_argument(
        'output_csv',
        type=Path,
        help='Output CSV file with extracted features',
    )

    parser.add_argument(
        '--tshark',
        type=str,
        default='tshark',
        help='Path to TShark executable (default: tshark)',
    )

    parser.add_argument(
        '--features-json',
        type=Path,
        help='Path to features.json (default: use built-in feature list)',
    )

    parser.add_argument(
        '--model-dir',
        type=Path,
        help='Path to model directory for validation (optional)',
    )

    parser.add_argument(
        '--display-filter',
        type=str,
        default='mqtt',
        help='TShark display filter (default: mqtt)',
    )

    parser.add_argument(
        '--decode-as',
        type=str,
        help="TShark decode-as mapping, e.g. 'tcp.port==1884,mqtt'",
    )

    parser.add_argument(
        '--report',
        type=Path,
        help='Path to save validation report JSON (optional)',
    )

    parser.add_argument(
        '--summary',
        type=Path,
        help='Path to save human-readable validation summary (optional)',
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging',
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("=" * 60)
    logger.info("MQTTGuard Feature Extraction")
    logger.info("=" * 60)
    logger.info(f"Input: {args.input_pcap}")
    logger.info(f"Output: {args.output_csv}")
    logger.info(f"TShark: {args.tshark}")
    logger.info(f"Display filter: {args.display_filter}")
    if args.decode_as is not None:
        logger.info(f"Decode as: {args.decode_as}")

    try:
        # Initialize extractor
        extractor = FeatureExtractor(
            tshark_path=args.tshark,
            features_json_path=args.features_json,
            decode_as=args.decode_as,
        )

        # Verify TShark is installed
        logger.info("Verifying TShark installation...")
        extractor.verify_tshark_installed()

        # Extract features
        logger.info("Starting feature extraction...")
        extraction_result = extractor.extract_from_pcap(
            pcap_path=args.input_pcap,
            output_csv_path=args.output_csv,
            display_filter=args.display_filter,
        )

        logger.info(f"Extraction completed in {extraction_result.extraction_time_seconds:.2f}s")
        logger.info(f"Records extracted: {extraction_result.record_count}")

        if extraction_result.errors:
            logger.error("Extraction errors:")
            for error in extraction_result.errors:
                logger.error(f"  - {error}")

        if extraction_result.warnings:
            logger.warning("Extraction warnings:")
            for warning in extraction_result.warnings:
                logger.warning(f"  - {warning}")

        # Validate if model directory provided
        validation_report = None
        if args.model_dir:
            logger.info("Validating extracted features...")
            validator = FeatureValidator(model_dir=args.model_dir)

            # Load the extracted CSV
            import pandas as pd
            df = pd.read_csv(args.output_csv, dtype=str, na_values=[], keep_default_na=False)

            validation_report = validator.validate(df, input_file=str(args.input_pcap))

            logger.info(f"Validation completed: {validation_report.is_compatible}")
            logger.info(f"Valid records: {validation_report.valid_records}/{validation_report.total_records}")

            # Generate and print summary
            summary = validator.generate_summary(validation_report)
            print("\n" + summary)

            # Save reports if requested
            if args.report:
                validator.save_report(validation_report, args.report)
                logger.info(f"Saved validation report to {args.report}")

            if args.summary:
                with args.summary.open('w', encoding='utf-8') as f:
                    f.write(summary)
                logger.info(f"Saved validation summary to {args.summary}")

        # Generate extraction report
        extraction_report = {
            'input_file': str(args.input_pcap),
            'output_csv': str(args.output_csv),
            'extraction_time_utc': datetime.now().isoformat(),
            'tshark_version': extraction_result.tshark_version,
            'record_count': extraction_result.record_count,
            'extraction_time_seconds': extraction_result.extraction_time_seconds,
            'errors': extraction_result.errors,
            'warnings': extraction_result.warnings,
            'validation': {
                'is_compatible': validation_report.is_compatible if validation_report else None,
                'valid_records': validation_report.valid_records if validation_report else None,
                'total_records': validation_report.total_records if validation_report else None,
            } if validation_report else None,
        }

        # Save extraction report alongside output CSV
        report_path = args.output_csv.with_suffix('.json')
        with report_path.open('w', encoding='utf-8') as f:
            json.dump(extraction_report, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved extraction report to {report_path}")

        # Exit with appropriate code
        if extraction_result.errors:
            logger.error("Extraction completed with errors")
            sys.exit(1)
        elif validation_report and not validation_report.is_compatible:
            logger.error("Validation failed - features are not compatible with model")
            sys.exit(1)
        else:
            logger.info("Extraction completed successfully")
            sys.exit(0)

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        sys.exit(1)
    except RuntimeError as e:
        logger.error(f"Runtime error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
