import json
import joblib
import sys
from pathlib import Path

MODEL_DIR = Path(
    r"C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127"
)

sys.path.insert(0, str(MODEL_DIR))
sys.path.insert(0, str(MODEL_DIR.parent / "mqtt_rf_source"))

print("Loading MQTTGuard model files...")

try:
    pipeline = joblib.load(MODEL_DIR / "frozen_pipeline.joblib")

    with open(MODEL_DIR / "features.json", encoding="utf-8") as file:
        features = json.load(file)

    with open(MODEL_DIR / "label_mapping.json", encoding="utf-8") as file:
        labels = json.load(file)

    print("\nSUCCESS! Model loaded.")
    print("Pipeline type:", type(pipeline).__name__)

    print("\nFeatures:")
    print(features)

    print("\nLabel mapping:")
    print(labels)

    print("\nMQTTGuard model verification completed!")

except Exception as error:
    print("\nModel verification failed.")
    print("Error:", error)