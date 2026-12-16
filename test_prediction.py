
import json
import urllib.request
import urllib.error
import pandas as pd

# Paths
csv_path = r"C:\MQTTGuard\data\Data\CSV\flood.csv"
features_path = r"C:\MQTTGuard\models\rf_baseline_seed7\20261015_151127\features.json"

# Load the exact feature names expected by the model
with open(features_path, "r", encoding="utf-8") as file:
    feature_names = json.load(file)

# Read one real row from the dataset
df = pd.read_csv(csv_path, nrows=1)

# Select only the 33 model features, in the required order
row = df.reindex(columns=feature_names).fillna(0)
features = row.iloc[0].to_dict()

# Convert NumPy values to ordinary Python values for JSON
features = {
    key: value.item() if hasattr(value, "item") else value
    for key, value in features.items()
}

# Send the prediction request to the running backend
payload = json.dumps({"features": features}).encode("utf-8")
request = urllib.request.Request(
    "http://127.0.0.1:8000/predict",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))
        print("Prediction API test successful!")
        print("API response:", result)

except urllib.error.HTTPError as error:
    print("API returned an error:", error.code)
    print(error.read().decode("utf-8"))

except Exception as error:
    print("Request failed:", str(error))

