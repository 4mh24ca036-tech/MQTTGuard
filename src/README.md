# MQTTGuard Feature Extraction Engine

Offline PCAP feature extraction engine for MQTTGuard. Extracts the exact 33 TCP/MQTT features from PCAP/PCAPNG files using TShark, preserving compatibility with the existing Random Forest model.

## Overview

This module provides a robust interface to extract network traffic features from PCAP files for intrusion detection using the trained MQTTGuard Random Forest classifier. The extraction engine:

- Uses TShark (Wireshark's command-line tool) for accurate field extraction
- Preserves the exact 33-feature format expected by the model
- Validates extracted features against the preprocessing pipeline
- Generates detailed validation reports
- Handles packet-type specific features appropriately

## Components

### 1. FeatureExtractor (`feature_extractor.py`)

Main class for extracting features from PCAP files.

**Key Features:**
- Loads 33 required features from `features.json` or uses built-in defaults
- Verifies TShark installation and version
- Executes TShark with proper field extraction parameters
- Parses tabular output into pandas DataFrame
- Validates column count and ordering
- Handles missing fields and empty captures

**Usage:**
```python
from feature_extractor import FeatureExtractor
from pathlib import Path

# Initialize extractor
extractor = FeatureExtractor(tshark_path='tshark')

# Extract features
result = extractor.extract_from_pcap(
    pcap_path=Path('input.pcap'),
    output_csv_path=Path('output.csv'),
    display_filter='mqtt'
)

print(f"Extracted {result.record_count} records")
```

### 2. FeatureValidator (`feature_validator.py`)

Validates extracted features against the preprocessing pipeline.

**Key Features:**
- Checks column count, names, and ordering
- Validates value ranges (e.g., QoS 0-2, msgtype 1-15)
- Detects missing values and empty rows
- Identifies unseen categorical values
- Loads category vocabularies from saved preprocessing
- Generates detailed validation reports

**Usage:**
```python
from feature_validator import FeatureValidator
import pandas as pd

# Initialize validator
validator = FeatureValidator(model_dir=Path('../models/rf_baseline_seed7/20261015_151127'))

# Load extracted features
df = pd.read_csv('output.csv')

# Validate
report = validator.validate(df, input_file='input.pcap')

# Print summary
print(validator.generate_summary(report))

# Save report
validator.save_report(report, Path('validation_report.json'))
```

### 3. extract_pcap.py

Command-line interface for feature extraction.

**Usage:**
```bash
# Basic extraction
python extract_pcap.py input.pcap output.csv

# With validation
python extract_pcap.py input.pcap output.csv \
    --model-dir ../models/rf_baseline_seed7/20261015_151127 \
    --report validation_report.json \
    --summary validation_summary.txt

# Custom TShark path
python extract_pcap.py input.pcap output.csv --tshark /usr/local/bin/tshark

# Custom display filter
python extract_pcap.py input.pcap output.csv --display-filter "tcp.port == 1883"

# Decode MQTT carried on a non-standard TCP port
python extract_pcap.py input.pcap output.csv --decode-as "tcp.port==1884,mqtt"
```

## Dependencies

### Required

- Python 3.9+
- pandas
- TShark (from Wireshark installation)

### Installation

**Install Python dependencies:**
```bash
pip install pandas
```

**Install TShark:**

**Windows:**
- Download and install Wireshark from https://www.wireshark.org/download.html
- TShark is installed automatically with Wireshark
- Add Wireshark installation directory to system PATH

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install tshark
```

**Linux (CentOS/RHEL):**
```bash
sudo yum install wireshark
```

**macOS:**
```bash
brew install wireshark
```

### Verify Installation

```bash
# Check TShark version
tshark -v

# Should output something like:
# TShark (Wireshark) 4.0.0
```

## Configuration

### TShark Path

If TShark is not in your system PATH, specify the path:

```python
extractor = FeatureExtractor(tshark_path='/path/to/tshark')
```

Or via command line:
```bash
python extract_pcap.py input.pcap output.csv --tshark /path/to/tshark
```

### Decode-As Mapping

By default, no TShark decode-as mapping is added, preserving the existing
behavior. For MQTT traffic on a non-standard port, pass the TShark mapping:

```bash
python extract_pcap.py input.pcap output.csv --decode-as "tcp.port==1884,mqtt"
```

The mapping is passed to TShark as `-d` and its following argument.

### Features List

By default, the extractor uses the built-in 33-feature list. To use a custom features.json:

```python
extractor = FeatureExtractor(features_json_path=Path('custom_features.json'))
```

Or via command line:
```bash
python extract_pcap.py input.pcap output.csv --features-json custom_features.json
```

### Model Directory for Validation

To validate against the trained model's preprocessing:

```python
validator = FeatureValidator(model_dir=Path('models/rf_baseline_seed7/20261015_151127'))
```

Or via command line:
```bash
python extract_pcap.py input.pcap output.csv \
    --model-dir models/rf_baseline_seed7/20261015_151127
```

## The 33 Features

The extractor extracts these exact features in this order:

### TCP Features (3)
1. `tcp.flags` - TCP control flags (hex string)
2. `tcp.time_delta` - Time since previous packet in stream (seconds)
3. `tcp.len` - TCP payload length (bytes)

### MQTT CONNACK Features (4)
4. `mqtt.conack.flags` - CONNACK flags byte (hex string)
5. `mqtt.conack.flags.reserved` - Reserved bit (0/1)
6. `mqtt.conack.flags.sp` - Session Present flag (0/1)
7. `mqtt.conack.val` - CONNACK return code (integer)

### MQTT CONNECT Flag Features (8)
8. `mqtt.conflag.cleansess` - Clean Session flag (0/1)
9. `mqtt.conflag.passwd` - Password flag (0/1)
10. `mqtt.conflag.qos` - Will QoS level (0-3)
11. `mqtt.conflag.reserved` - Reserved bit (0/1)
12. `mqtt.conflag.retain` - Will Retain flag (0/1)
13. `mqtt.conflag.uname` - Username flag (0/1)
14. `mqtt.conflag.willflag` - Will flag (0/1)
15. `mqtt.conflags` - Complete CONNECT flags byte (hex string)

### MQTT General Message Features (8)
16. `mqtt.dupflag` - DUP flag (0/1)
17. `mqtt.hdrflags` - Header flags byte (hex string)
18. `mqtt.kalive` - Keep Alive timer (seconds)
19. `mqtt.len` - Remaining length field (bytes)
20. `mqtt.msg` - Message payload (string/bytes)
21. `mqtt.msgid` - Message ID (integer)
22. `mqtt.msgtype` - Message type (1-15)

### MQTT Protocol Metadata (2)
23. `mqtt.proto_len` - Protocol name length (integer)
24. `mqtt.protoname` - Protocol name (string, e.g., "MQTT")

### MQTT QoS and Retain (2)
25. `mqtt.qos` - QoS level (0-2)
26. `mqtt.retain` - Retain flag (0/1)

### MQTT Subscription Features (2)
27. `mqtt.sub.qos` - Requested QoS in SUBSCRIBE (0-2)
28. `mqtt.suback.qos` - Granted QoS in SUBACK (0-2)

### MQTT Version and Will Features (5)
29. `mqtt.ver` - Protocol version (3/4/5)
30. `mqtt.willmsg` - Will message payload (string/bytes)
31. `mqtt.willmsg_len` - Will message length (integer)
32. `mqtt.willtopic` - Will topic (string)
33. `mqtt.willtopic_len` - Will topic length (integer)

## Output Format

### CSV Output

The extractor generates a CSV file with:
- Header row with the 33 feature names in exact order
- One row per MQTT packet
- Empty strings for missing/NA values (not NaN)
- Hex strings preserved as-is (e.g., "0x00000002")
- No index column

### Validation Report

When validation is enabled, generates a JSON report with:
```json
{
  "input_file": "input.pcap",
  "validation_time": "2024-01-01T00:00:00",
  "total_records": 1000,
  "valid_records": 995,
  "incompatible_records": 5,
  "missing_value_stats": {
    "tcp.flags": 10
  },
  "unseen_category_stats": {
    "mqtt.protoname": ["MQIsdp"]
  },
  "column_errors": [],
  "value_errors": ["Unseen categories in mqtt.protoname"],
  "warnings": ["Warning message"],
  "is_compatible": false
}
```

### Human-Readable Summary

The validation summary includes:
- Input file and validation time
- Record counts (total, valid, incompatible)
- Compatibility status
- Column errors and warnings
- Value errors
- Missing value statistics
- Unseen category statistics

## Known Limitations

### 1. Packet-Type Specific Features

Many features only exist in specific MQTT message types:
- `mqtt.conack.*` - Only in CONNACK packets
- `mqtt.conflag.*` - Only in CONNECT packets
- `mqtt.will*` - Only in CONNECT packets with willflag=1
- `mqtt.msg` - Only in PUBLISH packets
- `mqtt.msgid` - Not in QoS 0 PUBLISH or CONNECT/CONNACK
- `mqtt.sub.qos` - Only in SUBSCRIBE packets
- `mqtt.suback.qos` - Only in SUBACK packets

**Handling:** TShark returns empty strings for absent fields. The extractor preserves these empty strings. The preprocessing pipeline fills missing values with 0.

### 2. Encrypted MQTT (MQTTS)

The extractor cannot process encrypted MQTT traffic (port 8883) without TLS decryption keys.

**Workaround:** 
- Use plaintext MQTT (port 1883)
- Provide TLS key material to TShark using SSLKEYLOGFILE
- Terminate TLS at the broker for monitoring

### 3. Multiple MQTT Messages per TCP Packet

If TCP carries multiple MQTT messages in one segment, TShark's default field extraction may only return the first.

**Workaround:** This is rare in typical IoT traffic. If encountered, use TShark's `-T json` output to access all layers.

### 4. Category Vocabulary Mismatch

The pretrained model has fixed category vocabularies. Unseen categories will cause encoding errors.

**Handling:** The validator detects unseen categories and reports them. Options:
- Strict mode: Reject unseen categories (current behavior)
- Retrain model: Add new categories and retrain
- Manual mapping: Map unseen to known categories (requires code changes)

### 5. Memory Usage for Large PCAPs

For very large PCAP files (>1GB), the CSV output may consume significant memory.

**Workaround:** The extractor streams TShark output directly to file, but pandas reads the entire CSV into memory for validation. For extremely large files, process in chunks or skip validation.

## Testing

### Run Unit Tests

```bash
# From project root
pytest tests/ -v

# Run specific test file
pytest tests/test_feature_extractor.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

### Test Coverage

The test suite includes:
- Initialization tests (default features, JSON loading)
- TShark version detection tests
- Command building tests
- Output parsing tests
- Column validation tests
- Extraction error handling tests
- Validation tests (columns, values, categories)
- Report generation tests

**Important:** End-to-end tests with real PCAP files are not included as they require actual TShark installation and MQTT traffic. The unit tests use mocks to test all logic paths.

## Integration with FastAPI

Once features are extracted to CSV, they can be sent to the existing FastAPI prediction endpoint:

```python
import pandas as pd
import requests

# Load extracted features
df = pd.read_csv('output.csv')

# Send to prediction API
for _, row in df.iterrows():
    response = requests.post(
        'http://localhost:8000/predict',
        json={'features': row.to_dict()}
    )
    print(response.json())
```

## Troubleshooting

### TShark Not Found

**Error:** `RuntimeError: TShark not found at 'tshark'`

**Solution:**
1. Install Wireshark/TShark
2. Add installation directory to PATH
3. Or specify path: `--tshark /path/to/tshark`

### TShark Version Check Fails

**Error:** `RuntimeError: TShark version check failed`

**Solution:**
1. Verify TShark works: `tshark -v`
2. Check for corrupted installation
3. Reinstall Wireshark

### No MQTT Packets Found

**Warning:** `No MQTT packets found in PCAP file`

**Solution:**
1. Verify PCAP contains MQTT traffic
2. Check display filter: try `tcp.port == 1883` instead of `mqtt`
3. Verify port number (1883 for plaintext, 8883 for encrypted)

### Unseen Categories

**Error:** `Unseen categories in mqtt.protoname: ['MQIsdp']`

**Solution:**
1. This indicates protocol version mismatch
2. MQTT 3.1 uses "MQIsdp", MQTT 3.1.1 uses "MQTT"
3. Options: retrain model with new categories, or filter traffic

### Column Count Mismatch

**Error:** `Expected 33 columns, got 32`

**Solution:**
1. TShark version may not support all fields
2. Check TShark version (4.0+ recommended)
3. Verify display filter is not excluding fields

## Security Considerations

### Sensitive Data

The extractor preserves all field values, including:
- MQTT message payloads (`mqtt.msg`)
- Will messages (`mqtt.willmsg`)
- Client IDs (`mqtt.clientid` - not extracted but in full PCAP)

**Recommendations:**
- Do not log extracted features in production
- Secure storage of extracted CSV files
- Redact sensitive fields before sharing
- Follow data retention policies

### Subprocess Execution

The extractor executes TShark as a subprocess. Never use `shell=True` (current implementation does not).

**Best Practices:**
- Validate input file paths
- Use absolute paths
- Run with minimal privileges
- Monitor for unusual subprocess behavior

## Performance

### Typical Throughput

Approximate extraction rates (varies by hardware):
- Small PCAPs (<100MB): ~10,000 packets/second
- Medium PCAPs (100MB-1GB): ~5,000 packets/second
- Large PCAPs (>1GB): ~2,000 packets/second

### Optimization Tips

1. **Use display filters** to reduce packet count:
   ```bash
   python extract_pcap.py input.pcap output.csv --display-filter "mqtt.msgtype == 3"
   ```

2. **Skip validation** for speed:
   ```bash
   python extract_pcap.py input.pcap output.csv
   # (omit --model-dir)
   ```

3. **Process in batches** for multiple files:
   ```bash
   for pcap in *.pcap; do
       python extract_pcap.py "$pcap" "${pcap%.pcap}.csv"
   done
   ```

## Next Steps

### Phase 2 Implementation Sequence

1. ✅ **PCAP File Processing (Batch)** - COMPLETED
   - TShark extraction script
   - Null value handling
   - Feature validation
   - CSV output

2. **Live Capture (Real-Time)** - PENDING
   - Scapy packet capture
   - Streaming pipeline
   - Real-time prediction

3. **Validation & Testing** - PENDING
   - Back-testing with MQTTset PCAPs
   - Category vocabulary verification
   - Performance testing

## References

- [MQTTset Dataset Paper](https://www.mdpi.com/1424-8220/20/22/6578)
- [Wireshark MQTT Dissector](https://www.wireshark.org/docs/dfref/m/mqtt.html)
- [MQTT Protocol Specification](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.pdf)
- [TShark Manual](https://www.wireshark.org/docs/man-pages/tshark.html)

## License

This feature extraction engine is part of the MQTTGuard project. Refer to the main project license for usage terms.
