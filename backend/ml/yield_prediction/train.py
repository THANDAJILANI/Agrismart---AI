"""
Train Crop Yield Regression Model on real Indian Agricultural Crop Yield Dataset.
Sources: data.gov.in / DES (desagri.gov.in) / Kaggle India Crop Yield Dataset.
Expected CSV path: ml/datasets/raw/yield_prediction/crop_yield.csv
Supported columns: Crop, Season, State, Area, Annual_Rainfall, Fertilizer, Pesticide, Yield
(or District-level APY.csv with State_Name, District_Name, Season, Crop, Area, Production)
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.utils.registry import DATASETS_DIR, REGISTRY_DIR, save_model_metadata

MODEL_PATH = REGISTRY_DIR / "yield_prediction_model.joblib"
CAT_FEATURES = ["Crop", "Season", "State"]
NUM_FEATURES = ["Area", "Annual_Rainfall", "Temperature", "Soil_pH", "Soil_N", "Irrigation"]


def _prepare_yield_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    rename_map = {}
    for c in df.columns:
        cl = c.strip().lower()
        if cl in {"crop"}:
            rename_map[c] = "Crop"
        elif cl in {"season"}:
            rename_map[c] = "Season"
        elif cl in {"state", "state_name"}:
            rename_map[c] = "State"
        elif cl in {"area"}:
            rename_map[c] = "Area"
        elif cl in {"annual_rainfall", "rainfall"}:
            rename_map[c] = "Annual_Rainfall"
        elif cl in {"temperature", "temp"}:
            rename_map[c] = "Temperature"
        elif cl in {"soil_ph", "ph"}:
            rename_map[c] = "Soil_pH"
        elif cl in {"soil_n", "nitrogen", "n"}:
            rename_map[c] = "Soil_N"
        elif cl in {"irrigation"}:
            rename_map[c] = "Irrigation"
        elif cl in {"yield"}:
            rename_map[c] = "Yield"
        elif cl in {"production"}:
            rename_map[c] = "Production"
    df = df.rename(columns=rename_map)

    if "Yield" not in df.columns and {"Production", "Area"}.issubset(df.columns):
        df = df[df["Area"] > 0]
        df["Yield"] = df["Production"] / df["Area"]

    # Fill optional environmental columns with NaN (handled by SimpleImputer) if absent in APY CSV
    for col in NUM_FEATURES:
        if col not in df.columns:
            df[col] = np.nan

    df = df.dropna(subset=["Crop", "Season", "State", "Yield"])
    for c in CAT_FEATURES:
        df[c] = df[c].astype(str).str.strip()
    df["Yield"] = pd.to_numeric(df["Yield"], errors="coerce")
    df = df[df["Yield"].notna() & (df["Yield"] >= 0) & (df["Yield"] < 150)]
    return df


def train_yield_model(csv_path: Path):
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Crop yield dataset not found at {csv_path}. "
            "Download Indian crop yield / APY dataset from data.gov.in or Kaggle."
        )

    raw_df = pd.read_csv(csv_path)
    df = _prepare_yield_df(raw_df)

    # Keep columns that actually have non-null values in dataset so imputer never drops columns
    active_num_features = [c for c in NUM_FEATURES if df[c].notna().any()]
    X = df[CAT_FEATURES + active_num_features]
    y = df["Yield"]

    X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.30, random_state=42)
    X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.50, random_state=42)

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_FEATURES),
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                active_num_features,
            ),
        ]
    )

    model = Pipeline([
        ("prep", preprocessor),
        (
            "reg",
            RandomForestRegressor(
                n_estimators=180,
                max_depth=18,
                min_samples_leaf=3,
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ])
    model.fit(X_train, y_train)

    val_pred = model.predict(X_val)
    test_pred = model.predict(X_test)

    mae = float(mean_absolute_error(y_test, test_pred))
    rmse = float(root_mean_squared_error(y_test, test_pred))
    r2 = float(r2_score(y_test, test_pred))

    version = f"v1.0-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"
    joblib.dump(
        {
            "pipeline": model,
            "cat_features": CAT_FEATURES,
            "num_features": active_num_features,
            "known_crops": sorted(df["Crop"].unique().tolist()),
            "known_states": sorted(df["State"].unique().tolist()),
            "version": version,
        },
        MODEL_PATH,
    )

    metrics = {
        "val_mae": round(float(mean_absolute_error(y_val, val_pred)), 4),
        "test_mae": round(mae, 4),
        "test_rmse": round(rmse, 4),
        "test_r2": round(r2, 4),
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
    }

    save_model_metadata(
        "yield_prediction",
        {
            "version": version,
            "algorithm": "RandomForestRegressor (Scikit-learn)",
            "dataset": f"India Crop Yield Dataset ({csv_path.name})",
            "model_path": str(MODEL_PATH),
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    print("Trained yield prediction model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        type=Path,
        default=DATASETS_DIR / "raw" / "yield_prediction" / "crop_yield.csv",
    )
    args = parser.parse_args()
    train_yield_model(args.csv)
