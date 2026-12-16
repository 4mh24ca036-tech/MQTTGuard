# TShark Integration

<cite>
**Referenced Files in This Document**
- [feature_extractor.py](file://src/feature_extractor.py)
- [extract_pcap.py](file://src/extract_pcap.py)
- [test_feature_extractor.py](file://tests/test_feature_extractor.py)
- [README.md](file://src/README.md)
- [FEATURE_EXTRACTION_README.md](file://FEATURE_EXTRACTION_README.md)
</cite>

## Table of Contents
1. [Introduction](#introduction)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Architecture Overview](#architecture-overview)
5. [Detailed Component Analysis](#detailed-component-analysis)
6. [Dependency Analysis](#dependency-analysis)
7. [Performance Considerations](#performance-considerations)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [Conclusion](#conclusion)

## Introduction
This document explains how MQTTGuard integrates with TShark to extract a fixed set of 33 TCP/MQTT features from PCAP and PCAPNG files. The integration centers on the `FeatureExtractor` class, which builds TShark commands, runs them through the operating system process interface, parses CSV output into a pandas DataFrame, validates column structure, and writes feature records to CSV. It also documents command building, display filters, field selection, output formatting, TShark version detection, error handling, timeout behavior, decode-as mappings for non-standard ports, path resolution, permissions, cross-platform considerations, and installation/configuration troubleshooting.

## Project Structure
The TShark integration is implemented primarily under `src`, with CLI entry points and tests supporting it:

- `src/feature_extractor.py`: Core extraction logic, TShark command construction, version detection, parsing, validation, and CSV output.
- `src/extract_pcap.py`: Command-line interface that configures `FeatureExtractor`, invokes extraction, optionally validates against a model directory, and produces reports.
- `tests/test_feature_extractor.py`: Unit tests covering initialization, version detection, command building, decoding options, parsing, validation, and extraction flows using mocks.
- `src/README.md`: Installation instructions, configuration examples, limitations, and operational guidance.
- `FEATURE_EXTRACTION_README.md`: High-level project overview and status notes.

```mermaid
graph TB
CLI["CLI<br/>extract_pcap.py"] --> FE["FeatureExtractor<br/>feature_extractor.py"]
FE --> TSHARK["TShark Process"]
FE --> PANDAS["pandas DataFrame"]
FE --> CSV["Output CSV"]
TESTS["Unit Tests<br/>test_feature_extractor.py"] --> FE
DOCS["Documentation<br/>src/README.md<br/>FEATURE_EXTRACTION_README.md"] --> FE
```

**Diagram sources**
- [extract_pcap.py:30-149](file://src/extract_pcap.py#L30-L149)
- [feature_extractor.py:33-295](file://src/feature_extractor.py#L33-L295)
- [test_feature_extractor.py:23-189](file://tests/test_feature_extractor.py#L23-L189)
- [README.md:122-189](file://src/README.md#L122-L189)
- [FEATURE_EXTRACTION_README.md:59-99](file://FEATURE_EXTRACTION_README.md#L59-L99)

**Section sources**
- [feature_extractor.py:1-380](file://src/feature_extractor.py#L1-L380)
- [extract_pcap.py:1-240](file://src/extract_pcap.py#L1-L240)
- [test_feature_extractor.py:1-413](file://tests/test_feature_extractor.py#L1-L413)
- [README.md:122-189](file://src/README.md#L122-L189)
- [FEATURE_EXTRACTION_README.md:59-99](file://FEATURE_EXTRACTION_README.md#L59-L99)

## Core Components
- `FeatureExtractor`: Encapsulates all TShark interaction, including version detection, command building, execution, output parsing, column validation, and CSV writing.
- `ExtractionResult`: Dataclass capturing metadata about an extraction run, including input/output paths, record count, TShark version, elapsed time, errors, and warnings.
- CLI (`extract_pcap.py`): Parses user arguments (input PCAP, output CSV, TShark path, display filter, decode-as mapping, model directory), initializes `FeatureExtractor`, runs extraction, and optionally validates results against a trained model directory.

Key responsibilities:
- Load or validate the 33-feature list.
- Detect and cache TShark version.
- Build TShark commands with display filters, decode-as mappings, field selection, and CSV formatting options.
- Execute TShark via subprocess with appropriate error handling and timeouts.
- Parse TShark CSV output into a DataFrame and enforce expected schema.
- Write extracted features to CSV and return structured results.

**Section sources**
- [feature_extractor.py:21-380](file://src/feature_extractor.py#L21-L380)
- [extract_pcap.py:30-240](file://src/extract_pcap.py#L30-L240)

## Architecture Overview
The end-to-end flow starts at the CLI, which constructs a `FeatureExtractor` with optional parameters such as TShark path, custom features JSON, and decode-as mapping. The extractor verifies TShark availability, builds a TShark command, executes it, parses the output, validates columns, and writes CSV.

```mermaid
sequenceDiagram
participant User as "User"
participant CLI as "extract_pcap.py"
participant FE as "FeatureExtractor"
participant OS as "subprocess"
participant TSHARK as "TShark"
participant FS as "Filesystem"
User->>CLI : Run CLI with arguments
CLI->>FE : Initialize with tshark_path, features_json_path, decode_as
CLI->>FE : verify_tshark_installed()
FE->>OS : Run ["tshark", "-v"]
OS-->>FE : Version string or error
CLI->>FE : extract_from_pcap(pcap_path, output_csv_path, display_filter)
FE->>FS : Validate input file exists
FE->>FS : Ensure output directory exists
FE->>FE : _build_tshark_command(...)
FE->>OS : Run TShark command
OS-->>FE : stdout/stderr and return code
FE->>FE : _parse_tshark_output(stdout)
FE->>FE : _validate_columns(df)
FE->>FS : Write CSV
FE-->>CLI : ExtractionResult
CLI-->>User : Exit code and logs
```

**Diagram sources**
- [extract_pcap.py:30-149](file://src/extract_pcap.py#L30-L149)
- [feature_extractor.py:115-295](file://src/feature_extractor.py#L115-L295)

## Detailed Component Analysis

### FeatureExtractor Class
`FeatureExtractor` provides a robust interface to TShark for extracting exactly 33 TCP/MQTT fields required by the MQTTGuard preprocessing pipeline.

Key aspects:
- Default feature list: A fixed ordered list of 33 TShark field names used to ensure compatibility with the model’s preprocessing expectations.
- Custom features: Optional loading from a JSON file; validated to contain exactly 33 entries.
- Decode-as mapping: Optional TShark `-d` option to interpret traffic on non-standard ports as MQTT.
- Version detection: Executes `tshark -v`, caches the result, and raises clear errors if not found or timed out.
- Command building: Constructs TShark arguments for input file, display filter, decode-as, field export mode, CSV formatting, and per-field `-e` flags.
- Execution: Runs TShark via `subprocess.run`, captures stdout/stderr, handles non-zero return codes, and supports no timeout for large files while enforcing a short timeout for version checks.
- Parsing: Reads TShark CSV output into a pandas DataFrame, enforces exact column count, renames columns to match expected order, and preserves empty strings for missing fields.
- Validation: Checks column count, presence, extras, and ordering, recording errors and warnings.
- Output: Writes DataFrame to CSV and returns an `ExtractionResult`.

```mermaid
classDiagram
class FeatureExtractor {
+string tshark_path
+string[] features
+string decode_as
+string tshark_version
+verify_tshark_installed() bool
+extract_from_pcap(pcap_path, output_csv_path, display_filter) ExtractionResult
-_load_features(features_json_path) string[]
-_get_tshark_version() string
-_build_tshark_command(pcap_path, display_filter) string[]
-_parse_tshark_output(output) DataFrame
-_validate_columns(df, errors, warnings) void
}
class ExtractionResult {
+string input_file
+string output_csv
+int record_count
+string tshark_version
+float extraction_time_seconds
+string[] errors
+string[] warnings
}
FeatureExtractor --> ExtractionResult : "returns"
```

**Diagram sources**
- [feature_extractor.py:21-380](file://src/feature_extractor.py#L21-L380)

**Section sources**
- [feature_extractor.py:33-380](file://src/feature_extractor.py#L33-L380)

### Command Building Process
The `_build_tshark_command` method composes the TShark invocation with:
- Input file: `-r <pcap_path>`
- Optional decode-as mapping: `-d <mapping>` when configured
- Display filter: `-Y <display_filter>` (default `mqtt`)
- Field export mode: `-T fields`
- CSV formatting options:
  - Header row: `-E header=y`
  - Separator: `-E separator=,`
  - Quote style: `-E quote=d`
- Field selection: One `-e <field>` argument per feature in the configured list

This ensures deterministic CSV output with consistent quoting and separators, matching the preprocessing pipeline’s expectations.

```mermaid
flowchart TD
Start(["Build TShark Command"]) --> AddInput["Add '-r' and pcap path"]
AddInput --> CheckDecodeAs{"decode_as configured?"}
CheckDecodeAs --> |Yes| AddDecodeAs["Add '-d' and mapping"]
CheckDecodeAs --> |No| AddFilter["Add '-Y' display filter"]
AddDecodeAs --> AddFilter
AddFilter --> AddFormat["Add '-T fields' and CSV options"]
AddFormat --> AddFields["Append '-e <field>' for each feature"]
AddFields --> End(["Return command list"])
```

**Diagram sources**
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)

**Section sources**
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)

### Display Filters and Field Selection
- Display filter: Defaults to `mqtt`; can be customized via CLI `--display-filter`.
- Field selection: Uses the internal 33-feature list unless overridden by a valid `features.json`. Each field is appended as a separate `-e` argument to TShark.

Examples:
- Default: Filter MQTT packets and extract all 33 fields.
- Custom port filter: Use `tcp.port == 1883` to restrict to standard MQTT port.
- Non-standard port: Combine decode-as mapping with display filter to interpret traffic correctly.

**Section sources**
- [feature_extractor.py:42-77](file://src/feature_extractor.py#L42-L77)
- [feature_extractor.py:273-295](file://src/feature_extractor.py#L273-L295)
- [extract_pcap.py:85-96](file://src/extract_pcap.py#L85-L96)

### Output Formatting Options
TShark outputs CSV with:
- Header row enabled
- Comma separator
- Double-quote field quoting

The parser reads this CSV into a pandas DataFrame, preserving empty strings for absent fields and enforcing the exact expected column count and order.

**Section sources**
- [feature_extractor.py:283-295](file://src/feature_extractor.py#L283-L295)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)

### TShark Version Detection
Version detection:
- Executes `tshark -v` with a 10-second timeout.
- Caches the version string after the first successful call.
- Raises `RuntimeError` if TShark is not found or the version check times out.
- Logs version information during verification.

```mermaid
flowchart TD
Entry(["Get TShark Version"]) --> Cached{"Cached version?"}
Cached --> |Yes| ReturnCached["Return cached version"]
Cached --> |No| RunVersion["Run 'tshark -v' with timeout"]
RunVersion --> Success{"Return code == 0?"}
Success --> |Yes| ExtractLine["Extract first line as version"]
ExtractLine --> Cache["Cache version"]
Cache --> ReturnVersion["Return version"]
Success --> |No| RaiseError["Raise RuntimeError with stderr"]
```

**Diagram sources**
- [feature_extractor.py:115-147](file://src/feature_extractor.py#L115-L147)

**Section sources**
- [feature_extractor.py:115-147](file://src/feature_extractor.py#L115-L147)
- [test_feature_extractor.py:84-146](file://tests/test_feature_extractor.py#L84-L146)

### Error Handling Strategies
- File validation: Raises `FileNotFoundError` if input PCAP does not exist; warns on unexpected extensions.
- TShark execution: Captures stderr and return code; raises `RuntimeError` with detailed message on failure.
- Timeout handling: Version check has a 10-second timeout; extraction has no timeout to accommodate large files but catches `TimeoutExpired` and raises `RuntimeError`.
- Parsing validation: Raises `ValueError` if CSV cannot be parsed or column count mismatches expected features.
- Column validation: Records errors/warnings for missing/extra columns and incorrect ordering.

**Section sources**
- [feature_extractor.py:186-271](file://src/feature_extractor.py#L186-L271)
- [feature_extractor.py:297-380](file://src/feature_extractor.py#L297-L380)
- [test_feature_extractor.py:325-375](file://tests/test_feature_extractor.py#L325-L375)

### Timeout Management
- Version detection: Enforced 10-second timeout to prevent hanging on unresponsive TShark binaries.
- Extraction: No timeout to allow processing large PCAPs; however, any `TimeoutExpired` exception is caught and converted to a `RuntimeError`.

**Section sources**
- [feature_extractor.py:122-147](file://src/feature_extractor.py#L122-L147)
- [feature_extractor.py:216-254](file://src/feature_extractor.py#L216-L254)

### Decode-As Mappings for Non-Standard Ports
Use decode-as to tell TShark to treat traffic on a specific TCP port as MQTT:
- CLI example: `python extract_pcap.py input.pcap output.csv --decode-as tcp.port==1884,mqtt`
- Programmatic example: `FeatureExtractor(decode_as='tcp.port==1884,mqtt')`

The mapping is passed to TShark as `-d <mapping>` before the display filter.

**Section sources**
- [extract_pcap.py:40-41](file://src/extract_pcap.py#L40-L41)
- [extract_pcap.py:92-96](file://src/extract_pcap.py#L92-L96)
- [extract_pcap.py:133-137](file://src/extract_pcap.py#L133-L137)
- [feature_extractor.py:83-95](file://src/feature_extractor.py#L83-L95)
- [feature_extractor.py:280-281](file://src/feature_extractor.py#L280-L281)
- [test_feature_extractor.py:34-37](file://tests/test_feature_extractor.py#L34-L37)
- [test_feature_extractor.py:180-189](file://tests/test_feature_extractor.py#L180-L189)

### Path Resolution and Permissions
- TShark path: Defaults to `tshark` (resolved via PATH); can be explicitly provided via CLI `--tshark` or constructor parameter.
- Input PCAP: Must exist; unsupported extensions trigger a warning but do not block processing.
- Output directory: Automatically created if missing.
- Permissions: If TShark cannot read the PCAP or write the output CSV, subprocess will fail and raise a `RuntimeError`.

**Section sources**
- [feature_extractor.py:79-95](file://src/feature_extractor.py#L79-L95)
- [feature_extractor.py:186-200](file://src/feature_extractor.py#L186-L200)
- [extract_pcap.py:66-71](file://src/extract_pcap.py#L66-L71)

### Cross-Platform Compatibility
- Windows: Install Wireshark; add its installation directory to PATH so `tshark` resolves.
- Linux (Ubuntu/Debian): Install `tshark` package.
- Linux (CentOS/RHEL): Install `wireshark` package.
- macOS: Install Wireshark via Homebrew.

These steps ensure `tshark -v` succeeds and the extractor can locate the binary.

**Section sources**
- [README.md:122-150](file://src/README.md#L122-L150)

## Dependency Analysis
The integration depends on:
- Python standard library modules: `json`, `logging`, `subprocess`, `dataclasses`, `datetime`, `pathlib`, `typing`.
- Third-party libraries: `pandas` for CSV parsing and DataFrame operations.
- External tool: TShark executable invoked via subprocess.

```mermaid
graph LR
FE["FeatureExtractor"] --> SUB["subprocess"]
FE --> PD["pandas"]
FE --> LOG["logging"]
FE --> FS["pathlib"]
CLI["extract_pcap.py"] --> FE
CLI --> LOG
```

**Diagram sources**
- [feature_extractor.py:8-18](file://src/feature_extractor.py#L8-L18)
- [extract_pcap.py:9-17](file://src/extract_pcap.py#L9-L17)

**Section sources**
- [feature_extractor.py:8-18](file://src/feature_extractor.py#L8-L18)
- [extract_pcap.py:9-17](file://src/extract_pcap.py#L9-L17)

## Performance Considerations
- Large PCAPs: Extraction uses no timeout to accommodate large files; memory usage may increase due to CSV output and DataFrame parsing.
- Field selection: Using the default 33 fields balances completeness and performance; avoid adding unnecessary fields.
- Display filters: Restricting to MQTT reduces processing overhead compared to full-capture analysis.
- Decoding overhead: Decode-as mappings may introduce additional protocol dissection cost.

[No sources needed since this section provides general guidance]

## Troubleshooting Guide

### Common Integration Issues
- TShark not found:
  - Symptom: `RuntimeError` indicating TShark not found.
  - Cause: TShark not installed or not in PATH; incorrect `tshark_path`.
  - Resolution: Install Wireshark/TShark per platform instructions; verify with `tshark -v`; pass explicit path via CLI or constructor.

- Permission problems:
  - Symptom: TShark fails to read PCAP or write CSV.
  - Cause: Insufficient filesystem permissions.
  - Resolution: Adjust file/directory permissions or run with elevated privileges where necessary.

- Unexpected file extension:
  - Symptom: Warning about unexpected extension.
  - Cause: PCAP file uses non-standard suffix.
  - Resolution: Rename to `.pcap`, `.pcapng`, or `.cap`, or proceed despite warning if content is correct.

- No MQTT packets found:
  - Symptom: Empty DataFrame and warning.
  - Cause: Display filter excludes packets; traffic not recognized as MQTT.
  - Resolution: Adjust display filter or configure decode-as mapping for non-standard ports.

- Column mismatch:
  - Symptom: `ValueError` about expected vs actual column count.
  - Cause: TShark version or field naming differences; malformed output.
  - Resolution: Verify TShark version compatibility; ensure default 33-feature list or provide a valid `features.json`.

### TShark Installation and Configuration
- Windows:
  - Install Wireshark; add installation directory to PATH.
  - Verify with `tshark -v`.

- Linux (Ubuntu/Debian):
  - Install `tshark`.
  - Verify with `tshark -v`.

- Linux (CentOS/RHEL):
  - Install `wireshark`.
  - Verify with `tshark -v`.

- macOS:
  - Install Wireshark via Homebrew.
  - Verify with `tshark -v`.

- Custom TShark path:
  - CLI: `--tshark /path/to/tshark`
  - Constructor: `FeatureExtractor(tshark_path='/path/to/tshark')`

- Decode-as mapping:
  - CLI: `--decode-as tcp.port==1884,mqtt`
  - Constructor: `FeatureExtractor(decode_as='tcp.port==1884,mqtt')`

- Features list:
  - Default: Built-in 33-feature list.
  - Custom: Provide `features.json` with exactly 33 fields.

**Section sources**
- [README.md:122-189](file://src/README.md#L122-L189)
- [feature_extractor.py:115-147](file://src/feature_extractor.py#L115-L147)
- [feature_extractor.py:186-200](file://src/feature_extractor.py#L186-L200)
- [feature_extractor.py:297-337](file://src/feature_extractor.py#L297-L337)
- [extract_pcap.py:66-96](file://src/extract_pcap.py#L66-L96)

## Conclusion
MQTTGuard’s TShark integration is centered on a well-defined `FeatureExtractor` that reliably builds and executes TShark commands to extract a fixed set of 33 TCP/MQTT fields. The design emphasizes compatibility with the existing preprocessing pipeline, robust error handling, clear diagnostics, and flexible configuration for different environments and use cases. By following the installation and configuration guidance, users can integrate TShark across platforms, handle non-standard ports via decode-as mappings, and troubleshoot common issues effectively.

[No sources needed since this section summarizes without analyzing specific files]