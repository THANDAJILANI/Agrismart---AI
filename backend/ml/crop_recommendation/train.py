"""
Train Crop Recommendation Classifier on the real Crop Recommendation Dataset:
Source: https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
Expected CSV path: ml/datasets/raw/crop_recommendation/Crop_recommendation.csv
Columns: N, P, K, temperature, humidity, ph, rainfall, label
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.utils.registry import DATASETS_DIR, REGISTRY_DIR, save_model_metadata

MODEL_PATH = REGISTRY_DIR / "crop_recommendation_model.joblib"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def train_crop_model(csv_path: Path):
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Crop recommendation dataset not found at {csv_path}. "
            "Download Crop_recommendation.csv from Kaggle (atharvaingle/crop-recommendation-dataset)."
        )

    df = pd.read_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["label"])

    X = df[FEATURES]
    y = df["label"].astype(str).str.strip()

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=42
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=42
    )

    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        (
            "clf",
            RandomForestClassifier(
                n_estimators=300,
                max_depth=18,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ])
    pipeline.fit(X_train, y_train)

    val_preds = pipeline.predict(X_val)
    test_preds = pipeline.predict(X_test)
    val_acc = float(accuracy_score(y_val, val_preds))
    test_acc = float(accuracy_score(y_test, test_preds))
    test_f1 = float(f1_score(y_test, test_preds, average="weighted"))

    version = f"v1.0-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"
    joblib.dump({"pipeline": pipeline, "features": FEATURES, "version": version}, MODEL_PATH)

    metrics = {
        "val_accuracy": round(val_acc, 4),
        "test_accuracy": round(test_acc, 4),
        "test_weighted_f1": round(test_f1, 4),
        "num_classes": int(y.nunique()),
        "classes": sorted(y.unique().tolist()),
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
    }

    save_model_metadata(
        "crop_recommendation",
        {
            "version": version,
            "algorithm": "RandomForestClassifier (Scikit-learn)",
            "dataset": "Crop Recommendation Dataset (atharvaingle/crop-recommendation-dataset)",
            "model_path": str(MODEL_PATH),
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    print("Trained crop recommendation model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        type=Path,
        default=DATASETS_DIR / "raw" / "crop_recommendation" / "Crop_recommendation.csv",
    )
    args = parser.parse_args()
    train_crop_model(args.csv)
