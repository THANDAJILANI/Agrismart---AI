from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split

from ml.utils.registry import DATASETS_DIR, ModelNotTrainedError
from ml.yield_prediction.train import MODEL_PATH, _prepare_yield_df


def evaluate_yield_model(csv_path: Path) -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("Yield prediction model is not trained yet.")
    bundle = joblib.load(MODEL_PATH)
    pipeline = bundle["pipeline"]
    df = _prepare_yield_df(pd.read_csv(csv_path))
    X = df[bundle["cat_features"] + bundle["num_features"]]
    y = df["Yield"]
    _, X_temp, _, y_temp = train_test_split(X, y, test_size=0.30, random_state=42)
    _, X_test, _, y_test = train_test_split(X_temp, y_temp, test_size=0.50, random_state=42)

    preds = pipeline.predict(X_test)
    return {
        "version": bundle["version"],
        "mae": round(float(mean_absolute_error(y_test, preds)), 4),
        "rmse": round(float(root_mean_squared_error(y_test, preds)), 4),
        "r2_score": round(float(r2_score(y_test, preds)), 4),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate_yield_model(DATASETS_DIR / "raw" / "yield_prediction" / "crop_yield.csv"), indent=2))
