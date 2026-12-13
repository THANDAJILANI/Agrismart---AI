from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split

from ml.soil_analysis.train import CORE_FEATURES, MODEL_PATH, _encode_target, _normalize_columns
from ml.utils.registry import DATASETS_DIR, ModelNotTrainedError


def evaluate_soil_model(csv_path: Path) -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("Soil analysis model has not been trained yet.")
    bundle = joblib.load(MODEL_PATH)
    pipeline = bundle["pipeline"]

    df = _normalize_columns(pd.read_csv(csv_path)).dropna(subset=["Output"])
    X = df[CORE_FEATURES].apply(pd.to_numeric, errors="coerce")
    y = _encode_target(df["Output"])
    mask = y.notna()
    X, y = X[mask], y[mask].astype(int)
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
    out = evaluate_soil_model(DATASETS_DIR / "raw" / "soil_analysis" / "soil_fertility.csv")
    print(json.dumps({k: v for k, v in out.items() if k != "report"}, indent=2))
