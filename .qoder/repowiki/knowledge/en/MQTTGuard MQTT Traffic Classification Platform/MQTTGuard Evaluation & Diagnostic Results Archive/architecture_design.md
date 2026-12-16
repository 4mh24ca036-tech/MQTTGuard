This module is a results store with no executable code — it contains only data artifacts organized by experiment:
- `api_evaluation/` holds per-run classification outputs (`classification_report.json/.txt`, `confusion_matrix.csv`, `evaluation_summary.json`, `predictions.csv`) grouped under timestamped run directories (e.g. `run_YYYYMMDD_HHMMSS`).
- `filter_compatibility_20261108/` stores the two filter-compatibility test datasets (`test_a_mqtt_only.*`, `test_b_tcp_port.*`) alongside their JSON summaries and per-test validation files.
- `pcap_validation_20261108_1852/` records pcap-derived feature samples as CSV+JSON pairs.
- `phase_2c_detailed_diagnostic/` contains the full feature-level statistical manifest (`summary.json`, ~4k lines) plus a `feature_comparison.csv`; this file documents the 32-feature schema (`tcp.flags`, `mqtt.conflag.*`, etc.), source dtypes, null counts, distinct-value examples per dataset, and paths to the frozen pipeline / training sources it was generated against.
- `preprocessing_consistency.csv` is a row-level comparison between direct-model predictions and API predictions across six datasets (bruteforce, flood, malaria, malformed, slowite, legitimate), including HTTP status/error columns for failed API calls.

Dependency direction is one-way: these artifacts are consumed by downstream reporting/documentation but contain no importable Python code.