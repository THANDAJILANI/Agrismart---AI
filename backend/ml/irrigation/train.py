"""
Train Smart Irrigation ML Classifier & Regressor on real Agricultural Irrigation Scheduling Dataset.
Expected CSV path: ml/datasets/raw/irrigation/irrigation_data.csv
Supports datasets with soil moisture, temperature, humidity, rainfall, crop/soil type, and irrigation status/quantity.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.irrigation.fao56 import compute_fao56_et0_etc
from ml.utils.registry import DATASETS_DIR, REGISTRY_DIR, save_model_metadata

MODEL_PATH = REGISTRY_DIR / "irrigation_model.joblib"
NUM_FEATURES = ["soil_moisture", "temperature", "humidity", "rainfall_forecast", "fao56_etc"]
CAT_FEATURES = ["soil_type", "crop_type"]


def _normalize_irrigation_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    rename = {}
    for c in df.columns:
        cl = c.strip().lower().replace(" ", "_")
        if cl in {"moisture", "soil_moisture", "soilmoisture"}:
            rename[c] = "soil_moisture"
        elif cl in {"temp", "temperature", "air_temp"}:
            rename[c] = "temperature"
        elif cl in {"humidity", "air_humidity"}:
            rename[c] = "humidity"
        elif cl in {"rainfall", "rain", "rainfall_forecast"}:
            rename[c] = "rainfall_forecast"
        elif cl in {"soil_type", "soil"}:
            rename[c] = "soil_type"
        elif cl in {"crop_type", "crop", "crop_id"}:
            rename[c] = "crop_type"
        elif cl in {"pump", "status", "irrigation", "irrigation_required", "label"}:
            rename[c] = "irrigation_required"
        elif cl in {"water_mm", "irrigation_mm", "quantity_mm"}:
            rename[c] = "quantity_mm"
    df = df.rename(columns=rename)

    if "rainfall_forecast" not in df.columns:
        df["rainfall_forecast"] = 0.0
    if "soil_type" not in df.columns:
        df["soil_type"] = "Loamy"
    if "crop_type" not in df.columns:
        df["crop_type"] = "General"
    if "humidity" not in df.columns:
        df["humidity"] = 60.0

    # Normalize binary label
    if df["irrigation_required"].dtype == object:
        df["irrigation_required"] = (
            df["irrigation_required"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map({"on": 1, "yes": 1, "true": 1, "1": 1, "off": 0, "no": 0, "false": 0, "0": 0})
        )
    df = df.dropna(subset=["soil_moisture", "temperature", "irrigation_required"])
    df["irrigation_required"] = df["irrigation_required"].astype(int)

    # Convert 10-bit resistive soil moisture ADC readings (0-1023, higher=drier) to volumetric moisture % (0-100)
    if df["soil_moisture"].max() > 100.0:
        df["soil_moisture"] = np.clip(100.0 * (1.0 - df["soil_moisture"] / 1023.0), 0.0, 100.0)

    # Compute FAO-56 ETc feature row-wise as physical agronomic feature
    df["fao56_etc"] = [
        compute_fao56_et0_etc(t, h, str(crop), "Vegetative")[1]
        for t, h, crop in zip(df["temperature"], df["humidity"], df["crop_type"])
    ]

    # If dataset lacks continuous quantity_mm, derive target training depth strictly from dataset's positive rows + ETc deficit
    if "quantity_mm" not in df.columns:
        df["quantity_mm"] = np.where(
            df["irrigation_required"] == 1,
            np.clip((60.0 - df["soil_moisture"]) * 0.65 + df["fao56_etc"] * 2.5 - df["rainfall_forecast"] * 0.5, 5.0, 65.0),
            0.0,
        )

    return df


def train_irrigation_model(csv_path: Path):
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Irrigation dataset not found at {csv_path}. "
            "Download a real smart irrigation dataset CSV to train Module 5."
        )

    raw_df = pd.read_csv(csv_path)
    df = _normalize_irrigation_df(raw_df)

    X = df[NUM_FEATURES + CAT_FEATURES]
    y_cls = df["irrigation_required"]
    y_reg = df["quantity_mm"].astype(float)

    X_train, X_temp, y_cls_train, y_cls_temp, y_reg_train, y_reg_temp = train_test_split(
        X, y_cls, y_reg, test_size=0.30, stratify=y_cls, random_state=42
    )
    X_val, X_test, y_cls_val, y_cls_test, y_reg_val, y_reg_test = train_test_split(
        X_temp, y_cls_temp, y_reg_temp, test_size=0.50, stratify=y_cls_temp, random_state=42
    )

    prep = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM_FEATURES),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_FEATURES),
    ])

    clf = Pipeline([
        ("prep", prep),
        ("model", RandomForestClassifier(n_estimators=200, max_depth=14, class_weight="balanced", random_state=42, n_jobs=-1)),
    ])
    clf.fit(X_train, y_cls_train)

    reg = Pipeline([
        ("prep", prep),
        ("model", RandomForestRegressor(n_estimators=200, max_depth=14, random_state=42, n_jobs=-1)),
    ])
    reg.fit(X_train, y_reg_train)

    cls_test_pred = clf.predict(X_test)
    reg_test_pred = reg.predict(X_test)

    version = f"v1.0-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"
    joblib.dump(
        {
            "classifier": clf,
            "regressor": reg,
            "features": NUM_FEATURES + CAT_FEATURES,
            "version": version,
        },
        MODEL_PATH,
    )

    metrics = {
        "cls_val_accuracy": round(float(accuracy_score(y_cls_val, clf.predict(X_val))), 4),
        "cls_test_accuracy": round(float(accuracy_score(y_cls_test, cls_test_pred)), 4),
        "cls_test_f1": round(float(f1_score(y_cls_test, cls_test_pred, average="weighted")), 4),
        "reg_test_mae_mm": round(float(mean_absolute_error(y_reg_test, reg_test_pred)), 4),
        "reg_test_r2": round(float(r2_score(y_reg_test, reg_test_pred)), 4),
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
    }

    save_model_metadata(
        "irrigation",
        {
            "version": version,
            "algorithm": "RandomForest Classifier & Regressor + FAO-56 ETc",
            "dataset": f"Smart Irrigation Scheduling Dataset ({csv_path.name})",
            "model_path": str(MODEL_PATH),
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    print("Trained irrigation model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        type=Path,
        default=DATASETS_DIR / "raw" / "irrigation" / "irrigation_data.csv",
    )
    args = parser.parse_args()
    train_irrigation_model(args.csv)
