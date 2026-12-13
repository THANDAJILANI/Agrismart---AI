from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import joblib
import pandas as pd

from ml.irrigation.fao56 import compute_fao56_et0_etc
from ml.utils.registry import ModelNotTrainedError, REGISTRY_DIR

IRRIGATION_MODEL_PATH = REGISTRY_DIR / "irrigation_model.joblib"
_IRR_BUNDLE: Optional[dict] = None


def load_irrigation_model() -> None:
    global _IRR_BUNDLE
    if IRRIGATION_MODEL_PATH.exists():
        _IRR_BUNDLE = joblib.load(IRRIGATION_MODEL_PATH)


def predict_irrigation_schedule(
    soil_moisture: float,
    soil_type: str,
    crop_type: str,
    growth_stage: str,
    temperature: float,
    humidity: float,
    rainfall_forecast: float,
    weather_conditions: str,
    farm_area: float,
) -> Dict[str, Any]:
    if _IRR_BUNDLE is None:
        load_irrigation_model()
    if _IRR_BUNDLE is None:
        raise ModelNotTrainedError(
            "Smart irrigation ML model is not trained yet. Run ml/irrigation/train.py."
        )

    et0, etc = compute_fao56_et0_etc(temperature, humidity, crop_type, growth_stage)

    clf = _IRR_BUNDLE["classifier"]
    reg = _IRR_BUNDLE["regressor"]
    features = _IRR_BUNDLE["features"]
    version = _IRR_BUNDLE["version"]

    X_df = pd.DataFrame(
        [[soil_moisture, temperature, humidity, rainfall_forecast, etc, soil_type, crop_type]],
        columns=features,
    )
    probs = clf.predict_proba(X_df)[0]
    classes = list(clf.classes_)
    pos_idx = classes.index(1) if 1 in classes else int(probs.argmax())
    prob_irrigate = float(probs[pos_idx])

    irrigation_required = bool(clf.predict(X_df)[0] == 1)
    # Also respect heavy incoming rain (>= 20 mm) so water is conserved
    if rainfall_forecast >= 20.0:
        irrigation_required = False

    predicted_mm = float(reg.predict(X_df)[0]) if irrigation_required else 0.0
    recommended_mm = round(max(0.0, predicted_mm), 1)
    # 1 mm across 1 hectare = 10,000 liters
    estimated_liters = round(recommended_mm * farm_area * 10000.0, 0)

    if not irrigation_required:
        recommended_time = "Hold irrigation; monitor moisture in 48 hours"
        next_schedule = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d (Morning)")
    elif temperature >= 32:
        recommended_time = "Early Morning (5:30 AM – 8:00 AM) or Dusk to minimize evaporation"
        next_schedule = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d (Early Morning)")
    else:
        recommended_time = "Morning (6:00 AM – 9:30 AM)"
        next_schedule = (datetime.now(timezone.utc) + timedelta(days=4)).strftime("%Y-%m-%d (Morning)")

    conservation: List[str] = [
        "Use drip or micro-sprinkler irrigation where possible to cut conveyance & evaporation losses by 30–45%.",
        "Apply organic straw or crop-residue mulching around root zones to retain soil moisture.",
    ]
    if rainfall_forecast >= 5:
        conservation.append(
            f"Incoming rainfall ({rainfall_forecast} mm) reduces net irrigation demand ({weather_conditions})."
        )
    if soil_type.lower() == "sandy":
        conservation.append("Sandy soil drains rapidly — split irrigation into smaller, more frequent cycles.")

    confidence = round(prob_irrigate if irrigation_required else (1.0 - prob_irrigate), 4)

    return {
        "irrigation_required": irrigation_required,
        "recommended_quantity_mm": recommended_mm,
        "recommended_time": recommended_time,
        "estimated_water_liters": estimated_liters,
        "next_irrigation_schedule": next_schedule,
        "fao56_et0_mm_day": et0,
        "fao56_etc_mm_day": etc,
        "water_conservation_recommendations": conservation,
        "confidence": max(0.5, confidence),
        "model_version": version,
    }
