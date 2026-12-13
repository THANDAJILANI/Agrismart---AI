"""
Train Soil Health & Fertility ML Models on real Soil Fertility Dataset (ICAR / Kaggle Soil Health Card data).
Expected CSV path: ml/datasets/raw/soil_analysis/soil_fertility.csv
Expected core columns: N, P, K, pH, EC, OC, Output (0=Low/Poor, 1=Medium/Moderate, 2=High/Healthy)
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.utils.registry import DATASETS_DIR, REGISTRY_DIR, save_model_metadata

MODEL_PATH = REGISTRY_DIR / "soil_analysis_model.joblib"

# Core soil lab features used across datasets
CORE_FEATURES = ["N", "P", "K", "pH", "EC", "OC"]


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    col_map = {}
    for c in df.columns:
        cl = c.strip().lower()
        if cl in {"n", "nitrogen"}:
            col_map[c] = "N"
        elif cl in {"p", "phosphorus", "phosphorous"}:
            col_map[c] = "P"
        elif cl in {"k", "potassium"}:
            col_map[c] = "K"
        elif cl in {"ph", "soil_ph"}:
            col_map[c] = "pH"
        elif cl in {"ec", "electrical_conductivity"}:
            col_map[c] = "EC"
        elif cl in {"oc", "organic_carbon"}:
            col_map[c] = "OC"
        elif cl in {"output", "fertility", "label", "soil_health"}:
            col_map[c] = "Output"
    return df.rename(columns=col_map)


def _encode_target(y_raw: pd.Series) -> pd.Series:
    if y_raw.dtype == object or str(y_raw.dtype) in {"str", "string"}:
        mapping = {
            "low": 0,
            "poor": 0,
            "non fertile": 0,
            "non-fertile": 0,
            "not fertile": 0,
            "medium": 1,
            "moderate": 1,
            "less fertile": 1,
            "high": 2,
            "healthy": 2,
            "fertile": 2,
            "highly fertile": 2,
        }
        return y_raw.astype(str).str.strip().str.lower().map(mapping)
    return pd.to_numeric(y_raw, errors="coerce")


def train_soil_model(csv_path: Path):
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Soil fertility dataset not found at {csv_path}. "
            "Download a real soil fertility CSV (e.g., Kaggle Soil Fertility / ICAR Soil Health data)."
        )

    df = pd.read_csv(csv_path)
    df = _normalize_columns(df)
    missing_cols = [c for c in CORE_FEATURES + ["Output"] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Soil dataset missing required columns: {missing_cols}. Found: {list(df.columns)}")

    df = df.dropna(subset=["Output"])
    X = df[CORE_FEATURES].apply(pd.to_numeric, errors="coerce")
    y = _encode_target(df["Output"])
    valid_mask = y.notna()
    X, y = X[valid_mask], y[valid_mask].astype(int)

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
                n_estimators=250,
                max_depth=14,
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
    joblib.dump(
        {
            "pipeline": pipeline,
            "features": CORE_FEATURES,
            "version": version,
            "dataset_name": csv_path.name,
        },
        MODEL_PATH,
    )

    metrics = {
        "val_accuracy": round(val_acc, 4),
        "test_accuracy": round(test_acc, 4),
        "test_weighted_f1": round(test_f1, 4),
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "feature_medians": {col: round(float(np.nanmedian(X[col])), 3) for col in CORE_FEATURES},
    }

    save_model_metadata(
        "soil_analysis",
        {
            "version": version,
            "algorithm": "RandomForestClassifier (Scikit-learn)",
            "dataset": f"Soil Fertility Dataset ({csv_path.name})",
            "model_path": str(MODEL_PATH),
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    print("Trained soil analysis model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        type=Path,
        default=DATASETS_DIR / "raw" / "soil_analysis" / "soil_fertility.csv",
    )
    args = parser.parse_args()
    train_soil_model(args.csv)
