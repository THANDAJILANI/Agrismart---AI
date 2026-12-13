from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from ml.irrigation.train import CAT_FEATURES, MODEL_PATH, NUM_FEATURES, _normalize_irrigation_df
from ml.utils.registry import DATASETS_DIR, ModelNotTrainedError


def evaluate_irrigation_model(csv_path: Path) -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("Irrigation ML model is not trained yet.")
    bundle = joblib.load(MODEL_PATH)
    df = _normalize_irrigation_df(pd.read_csv(csv_path))
    X = df[NUM_FEATURES + CAT_FEATURES]
    y_cls = df["irrigation_required"]
    y_reg = df["quantity_mm"].astype(float)

    _, X_temp, _, yc_t, _, yr_t = train_test_split(X, y_cls, y_reg, test_size=0.30, stratify=y_cls, random_state=42)
    _, X_test, _, yc_test, _, yr_test = train_test_split(X_temp, yc_t, yr_t, test_size=0.50, stratify=yc_t, random_state=42)

    c_pred = bundle["classifier"].predict(X_test)
    r_pred = bundle["regressor"].predict(X_test)
    return {
        "version": bundle["version"],
        "cls_accuracy": round(float(accuracy_score(yc_test, c_pred)), 4),
        "cls_f1": round(float(f1_score(yc_test, c_pred, average="weighted")), 4),
        "reg_mae_mm": round(float(mean_absolute_error(yr_test, r_pred)), 4),
        "reg_r2": round(float(r2_score(yr_test, r_pred)), 4),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate_irrigation_model(DATASETS_DIR / "raw" / "irrigation" / "irrigation_data.csv"), indent=2))
