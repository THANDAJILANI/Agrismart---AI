from typing import Any, Dict, List, Optional
import joblib
import numpy as np
import pandas as pd
from ml.utils.registry import ModelNotTrainedError, REGISTRY_DIR

YIELD_MODEL_PATH = REGISTRY_DIR / "yield_prediction_model.joblib"
_YIELD_BUNDLE: Optional[dict] = None


def load_yield_model() -> None:
    global _YIELD_BUNDLE
    if YIELD_MODEL_PATH.exists():
        _YIELD_BUNDLE = joblib.load(YIELD_MODEL_PATH)


def predict_crop_yield(
    crop_type: str,
    state: str,
    district: str,
    season: str,
    cultivated_area: float,
    soil_parameters: Dict[str, float],
    rainfall: float,
    temperature: float,
    irrigation_available: bool,
    historical_yield: Optional[float],
) -> Dict[str, Any]:
    if _YIELD_BUNDLE is None:
        load_yield_model()
    if _YIELD_BUNDLE is None:
        raise ModelNotTrainedError(
            "Crop yield prediction ML model is not trained yet. Run ml/yield_prediction/train.py."
        )

    pipeline = _YIELD_BUNDLE["pipeline"]
    cat_features = _YIELD_BUNDLE["cat_features"]
    num_features = _YIELD_BUNDLE["num_features"]
    known_crops = _YIELD_BUNDLE.get("known_crops", [])
    known_states = _YIELD_BUNDLE.get("known_states", [])
    version = _YIELD_BUNDLE["version"]

    row: Dict[str, Any] = {
        "Crop": crop_type.strip(),
        "Season": season.strip(),
        "State": state.strip(),
        "Area": cultivated_area,
        "Annual_Rainfall": rainfall,
        "Temperature": temperature,
        "Soil_pH": soil_parameters.get("ph", 6.5),
        "Soil_N": soil_parameters.get("nitrogen", 80.0),
        "Irrigation": 1.0 if irrigation_available else 0.0,
    }
    ordered_cols = cat_features + num_features
    X_df = pd.DataFrame([[row[c] for c in ordered_cols]], columns=ordered_cols)

    # Transform input and get tree-level predictions for genuine prediction interval
    prep = pipeline.named_steps["prep"]
    reg = pipeline.named_steps["reg"]
    X_transformed = prep.transform(X_df)
    tree_preds = np.array([est.predict(X_transformed)[0] for est in reg.estimators_])

    pred_yield = float(np.mean(tree_preds))
    lower = float(np.percentile(tree_preds, 10))
    upper = float(np.percentile(tree_preds, 90))
    total_production = round(pred_yield * cultivated_area, 2)

    # Extract top important features from the trained Random Forest
    feature_names = prep.get_feature_names_out()
    importances = reg.feature_importances_
    top_idx = np.argsort(importances)[::-1][:5]
    important_factors = [
        {
            "factor": str(feature_names[i]).replace("cat__", "").replace("num__", "").replace("_", " "),
            "impact": f"{importances[i] * 100:.1f}% importance",
        }
        for i in top_idx
    ]

    limitations: List[str] = []
    if historical_yield is None:
        limitations.append(
            f"Local historical yield for {district} was not provided; forecast relies on state/crop patterns in the training dataset."
        )
    if crop_type.strip() not in known_crops:
        limitations.append(
            f"Crop '{crop_type}' was not seen verbatim in training categories; prediction generalizes from rainfall/area features."
        )
    if state.strip() not in known_states:
        limitations.append(
            f"State '{state}' was outside exact training categories; regional climate assumptions apply."
        )

    suggestions = [
        "Schedule irrigation at critical crop growth stages (flowering and grain/pod filling)."
        if irrigation_available
        else "Consider supplemental life-saving irrigation or drought-tolerant varieties.",
        "Align basal and top-dress NPK application with a recent laboratory Soil Health Card report.",
        "Monitor foliage weekly for early pest or fungal disease outbreaks to protect yield potential.",
    ]

    return {
        "expected_yield_per_hectare": round(pred_yield, 2),
        "total_expected_production": total_production,
        "confidence_interval": {
            "lower_per_hectare": round(lower, 2),
            "upper_per_hectare": round(upper, 2),
            "confidence_level": "80% Ensemble Interval",
        },
        "important_factors": important_factors,
        "productivity_suggestions": suggestions,
        "limitations": limitations,
        "model_version": version,
    }
