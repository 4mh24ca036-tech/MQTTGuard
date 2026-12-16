import numpy as np
import json
from pathlib import Path

MODEL_DIR = Path(
    r"C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127"
)

# Load saved predictions
data = np.load(MODEL_DIR / "test_predictions.npz")

y_true = data["y_true"]
y_pred = data["y_pred"]

# Load the class names
with open(MODEL_DIR / "label_mapping.json", "r") as file:
    label_mapping = json.load(file)

# Convert numeric labels into readable names
reverse_mapping = {
    int(value): key for key, value in label_mapping.items()
}

print("\nMQTTGuard - Saved Prediction Results")
print("-" * 40)

for i in range(10):
    actual = reverse_mapping[int(y_true[i])]
    predicted = reverse_mapping[int(y_pred[i])]

    print(f"Record {i + 1}: Actual = {actual}, Predicted = {predicted}")

print("\nTotal saved test predictions:", len(y_pred))
print("Saved predictions loaded successfully!")

