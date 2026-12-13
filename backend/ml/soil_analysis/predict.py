from typing import Any, Dict, List, Optional
import joblib
import pandas as pd
from ml.utils.registry import ModelNotTrainedError, REGISTRY_DIR

SOIL_MODEL_PATH = REGISTRY_DIR / "soil_analysis_model.joblib"
_SOIL_BUNDLE: Optional[dict] = None

HEALTH_LABELS = {
    0: ("Poor Soil Health", "Low Fertility"),
    1: ("Moderate Soil Health", "Medium Fertility"),
    2: ("Healthy / Fertile Soil", "High Fertility"),
}


def load_soil_model() -> None:
    global _SOIL_BUNDLE
    if SOIL_MODEL_PATH.exists():
        _SOIL_BUNDLE = joblib.load(SOIL_MODEL_PATH)


def predict_soil_health(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    moisture: float,
    temperature: float,
    electrical_conductivity: float,
    organic_carbon: float,
    soil_type: str,
) -> Dict[str, Any]:
    if _SOIL_BUNDLE is None:
        load_soil_model()
    if _SOIL_BUNDLE is None:
        raise ModelNotTrainedError(
            "Soil analysis ML model is not trained yet. Run ml/soil_analysis/train.py."
        )

    pipeline = _SOIL_BUNDLE["pipeline"]
    features = _SOIL_BUNDLE["features"]
    version = _SOIL_BUNDLE["version"]

    X_df = pd.DataFrame(
        [[nitrogen, phosphorus, potassium, ph, electrical_conductivity, organic_carbon]],
        columns=features,
    )
    probs = pipeline.predict_proba(X_df)[0]
    classes = list(pipeline.classes_)
    pred_idx = int(probs.argmax())
    pred_class = int(classes[pred_idx])
    confidence = float(probs[pred_idx])

    # Expected score on 0-100 scale derived from trained class probabilities: P(0)*30 + P(1)*65 + P(2)*95
    score_weights = {0: 30.0, 1: 65.0, 2: 95.0}
    health_score = round(sum(float(p) * score_weights.get(int(c), 60.0) for c, p in zip(classes, probs)), 1)

    health_class, fertility_level = HEALTH_LABELS.get(pred_class, ("Moderate Soil Health", "Medium Fertility"))

    deficiencies: List[str] = []
    fert_recs: List[str] = []
    improve_recs: List[str] = []

    if nitrogen < 140:
        deficiencies.append("Low Nitrogen (N)")
        fert_recs.append("Apply split doses of Nitrogen (Urea or Neem-coated Urea) or green manure.")
    if phosphorus < 10:
        deficiencies.append("Low Phosphorus (P)")
        fert_recs.append("Incorporate DAP or Single Super Phosphate (SSP) at basal application.")
    if potassium < 110:
        deficiencies.append("Low Potassium (K)")
        fert_recs.append("Supplement Muriate of Potash (MOP) or sulfate of potash based on crop target.")
    if ph < 5.5:
        deficiencies.append("Acidic Soil (pH < 5.5)")
        improve_recs.append("Apply agricultural lime (CaCO3) to raise soil pH toward 6.2–6.8.")
    elif ph > 8.2:
        deficiencies.append("Alkaline / Sodic Tendency (pH > 8.2)")
        improve_recs.append("Apply agricultural gypsum and organic compost to buffer high pH.")
    if organic_carbon < 0.5:
        deficiencies.append("Low Organic Carbon (< 0.5%)")
        improve_recs.append("Incorporate 5–8 tonnes/ha well-decomposed FYM, vermicompost, or crop residue mulching.")
    if electrical_conductivity > 2.0:
        deficiencies.append("Elevated Salinity (EC > 2.0 dS/m)")
        improve_recs.append("Improve sub-surface drainage and leach excess salts with good-quality water.")
    if moisture < 15:
        improve_recs.append(f"Low current soil moisture ({moisture}%) in {soil_type} soil; schedule pre-sowing irrigation.")
    if temperature > 36:
        improve_recs.append(f"High soil temperature ({temperature}°C); use organic mulch to conserve root-zone moisture.")

    if not deficiencies:
        deficiencies.append("No major NPK, pH, or organic carbon deficiency detected")
    if not fert_recs:
        fert_recs.append("Maintain balanced maintenance NPK fertilization tailored to the chosen crop.")
    if not improve_recs:
        improve_recs.append("Continue crop rotation with legumes and periodic Soil Health Card testing.")

    if pred_class == 2 and 6.0 <= ph <= 7.5:
        suitable = ["Rice", "Maize", "Wheat", "Sugarcane", "Banana", "Vegetables"]
    elif pred_class == 1:
        suitable = ["Pulses (Blackgram, Chickpea)", "Maize", "Cotton", "Groundnut", "Millets"]
    else:
        suitable = ["Millets (Bajra/Jowar)", "Pigeonpea", "Mothbeans", "Sesame (after organic amendment)"]

    return {
        "soil_health_class": health_class,
        "fertility_level": fertility_level,
        "soil_health_score": health_score,
        "nutrient_deficiencies": deficiencies,
        "suitable_crops": suitable,
        "fertilizer_recommendations": fert_recs,
        "improvement_recommendations": improve_recs,
        "confidence": round(confidence, 4),
        "model_version": version,
        "data_source": "Farmer Lab Soil Test + ML model trained on ICAR/Soil Fertility dataset",
    }
