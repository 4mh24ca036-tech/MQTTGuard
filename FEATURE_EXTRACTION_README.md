# MQTTGuard Feature Extraction Engine - Quick Start

## What's New

Added offline PCAP feature extraction engine to extract the 33 TCP/MQTT features from network traffic for use with the trained Random Forest model.

## Quick Start

### 1. Install Dependencies

```bash
# Python dependencies (already in requirements.txt)
pip install pandas

# Install TShark (Wireshark)
# Windows: Download from https://www.wireshark.org/download.html
# Linux: sudo apt-get install tshark
# macOS: brew install wireshark
```

### 2. Extract Features from PCAP

```bash
cd src
python extract_pcap.py ../data/test.pcap ../data/extracted_features.csv
```

### 3. Validate Against Model

```bash
python extract_pcap.py ../data/test.pcap ../data/extracted_features.csv \
    --model-dir ../models/rf_baseline_seed7/20261015_151127 \
    --report validation_report.json \
    --summary validation_summary.txt
```

### 4. Run Tests

```bash
# From project root
pytest tests/ -v
```

## File Structure

```
src/
├── feature_extractor.py    # Main extraction class
├── feature_validator.py    # Validation against preprocessing
├── extract_pcap.py         # Command-line interface
└── README.md               # Detailed documentation

tests/
├── test_feature_extractor.py  # Unit tests for extractor
├── test_feature_validator.py  # Unit tests for validator
└── __init__.py
```

## Key Features

- **TShark Integration**: Uses Wireshark's TShark for accurate field extraction
- **33-Feature Compatibility**: Extracts exact features expected by Random Forest model
- **Validation**: Checks against preprocessing pipeline and category vocabularies
- **Error Handling**: Robust handling of missing files, TShark errors, and invalid data
- **Reporting**: Detailed JSON and human-readable validation reports

## Limitations

- Requires TShark installation
- Cannot process encrypted MQTT (MQTTS) without TLS keys
- Packet-type specific features may be empty for non-applicable packets
- Unseen categorical values will cause encoding errors (by design)

## Documentation

See `src/README.md` for complete documentation including:
- Detailed component descriptions
- All 33 features explained
- Configuration options
- Troubleshooting guide
- Security considerations
- Performance tips

## Next Steps

The feature extraction engine is ready for Phase 2 implementation. Current status:

✅ **COMPLETED:**
- Offline PCAP file processing
- Feature extraction with TShark
- Feature validation
- Unit tests (42/42 passing)
- Documentation

⏳ **PENDING:**
- Testing with real PCAP files
- Live capture implementation
- Integration with FastAPI for real-time prediction
