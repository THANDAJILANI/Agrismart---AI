from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split

from ml.crop_recommendation.train import FEATURES, MODEL_PATH
from ml.utils.registry import DATASETS_DIR, ModelNotTrainedError


def evaluate_crop_model(csv_path: Path) -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("Crop recommendation model is not trained yet.")
    bundle = joblib.load(MODEL_PATH)
    pipeline = bundle["pipeline"]

    df = pd.read_csv(csv_path).dropna(subset=["label"])
    X = df[FEATURES]
    y = df["label"].astype(str).str.strip()
    _, X_temp, _, y_temp = train_test_split(X, y, test_size=0.30, stratify=y, random_state=42)
    _, X_test, _, y_test = train_test_split(X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=42)

    preds = pipeline.predict(X_test)
    return {
        "version": bundle["version"],
        "test_accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "test_weighted_f1": round(float(f1_score(y_test, preds, average="weighted")), 4),
        "report": classification_report(y_test, preds, output_dict=True, zero_division=0),
    }


if __name__ == "__main__":
    out = evaluate_crop_model(DATASETS_DIR / "raw" / "crop_recommendation" / "Crop_recommendation.csv")
    print(json.dumps({k: v for k, v in out.items() if k != "report"}, indent=2))
