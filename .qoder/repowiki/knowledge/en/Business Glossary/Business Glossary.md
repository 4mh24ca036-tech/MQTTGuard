---
kind: business_term
name: Business Glossary
category: business_term
scope:
    - '**'
---

### MQTTGuard
- Definition：The project's own name for an MQTT traffic classification system that loads a pre-trained six-class Random Forest model and classifies feature vectors extracted from PCAP/CSV captures of MQTT protocol traffic.

### baseline model
- Definition：The frozen six-class Random Forest artifact under `models/rf_baseline_seed7/20261015_151127/` (including `random_forest.joblib`, `preprocessing.joblib`, `features.json`, `label_mapping.json`). It is treated as immutable: batch inference must not retrain, reorder features, or alter its categorical vocabulary.
- Aliases：rf_baseline_seed7

### Batch Analysis
- Definition：The dashboard page and backend endpoint added to classify every row of an uploaded compatible MQTT feature CSV without manual per-row selection. It reports total/classified/rejected counts, per-class distributions, legitimate vs suspicious totals, processing time, and a downloadable results CSV.
- Aliases：batch CSV analysis、batch prediction

### Dataset label
- Definition：The ground-truth column present in some datasets (e.g. `target` in `data/Data/FINAL_CSV/test30_reduced.csv`) that is distinct from the model's predicted class. When absent (as in `legitimate_1w.csv` and `malaria.csv`), the dashboard shows `Dataset label: Unknown` rather than inferring labels from filenames.
- Aliases：ground-truth label

### Live MQTT monitoring
- Definition：A capability explicitly NOT implemented in this project: real-time capture and classification of MQTT packets flowing over the network. The current system only classifies pre-extracted CSV rows.
