import joblib
import sys
from pathlib import Path

MODEL_DIR = Path(
    r"C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127"
)

sys.path.insert(0, str(MODEL_DIR))
sys.path.insert(0, str(MODEL_DIR.parent / "mqtt_rf_source"))

print("Inspecting the saved MQTTGuard pipeline...")

pipeline = joblib.load(MODEL_DIR / "frozen_pipeline.joblib")

print("\nPipeline type:", type(pipeline).__name__)

print("\nPipeline steps:")

if hasattr(pipeline, "steps"):
    for name, step in pipeline.steps:
        print(f"- {name}: {type(step).__name__}")
else:
    print("This object does not expose pipeline steps.")

print("\nPipeline inspection completed.")
print("\nExpected input information:")

if hasattr(pipeline, "feature_names_in_"):
    print("Feature names:")
    print(pipeline.feature_names_in_)

if hasattr(pipeline, "n_features_in_"):
    print("Number of input features:", pipeline.n_features_in_)

print("\nPreprocessing component:")

preprocessor = pipeline.named_steps["preprocess"]

print("Component type:", type(preprocessor).__name__)

if hasattr(preprocessor, "feature_names_in_"):
    print("Preprocessor input features:")
    print(preprocessor.feature_names_in_)

print("\nRandom Forest information:")

rf_model = pipeline.named_steps["rf"]

print("Model type:", type(rf_model).__name__)
print("Number of input features:", getattr(rf_model, "n_features_in_", "Not available"))

print("\nPreprocessor information:")

preprocessor = pipeline.named_steps["preprocess"]

print("Preprocessor attributes:")

for attribute in ["feature_names_in_", "n_features_in_", "feature_names", "categories_"]:
    if hasattr(preprocessor, attribute):
        print(f"{attribute}:", getattr(preprocessor, attribute))

