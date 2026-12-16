---
kind: external_dependency
name: scikit-learn Random Forest Model
slug: scikit-learn
category: external_dependency
category_hints:
    - vendor_identity
scope:
    - '**'
---

### Identity

### Role in this repo
- The production model artifact lives at `models/rf_baseline_seed7/20261015_151127/random_forest.joblib` and is loaded by `backend/model.py` via joblib.
- It is paired with a frozen preprocessing pipeline and categorical vocabulary (`preprocessing.joblib`, `features.json`, `label_mapping.json`) that must be consumed in the exact saved feature order.

### Stable usage shape
- Do not retrain or modify the baseline artifacts under `models/rf_baseline_seed7/...`.
- New inference paths (e.g. batch) must reuse the same frozen pipeline and feature ordering rather than re-instantiating transformers independently.