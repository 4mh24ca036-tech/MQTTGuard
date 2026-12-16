# MQTTset Random Forest replication results

Seed 7 mixing and 70/30 split of the six raw CSVs; all 33 paper features; no balancing, scaling or feature selection.

Train records: 8,456,825; test records: 3,624,354.

| Metric | This run | Paper | Difference |
|---|---:|---:|---:|
| accuracy | 0.9967723903 | 0.9942991409 | +0.0024732495 |
| weighted_f1 | 0.9965927309 | 0.9943007214 | +0.0022920095 |
| training_seconds | 1037.5774740480 | 1375.6648000000 | -338.0873259520 |
| inference_seconds | 27.6331861320 | 35.8725000000 | -8.2393138680 |

Macro F1: 0.776438; balanced accuracy: 0.711791.

Timing measures fit/predict only, excluding data preparation and disk I/O. Hardware differs from the paper.

## Replication limits

- Historical dependency versions are unpinned; this is a modern-default replication.
- Raw files contain 130223 DoS rows; the released original train/test pair contains 130233.
- Fresh seed-7 mixing and splitting is not the released train70/test30 partition.
- Global category vocabulary is retained for replication; it sees test feature values but not test labels.
- No deduplication or group-separated split is introduced.

## Plots

![Normalized confusion matrix](confusion_matrix_normalized.png)

![Class metrics](class_metrics.png)

![Paper comparison](paper_comparison.png)

The frozen pipeline expects a DataFrame with named features and returns integer labels. Keep preprocessing.py importable when loading it. See label_mapping.json for label names.
