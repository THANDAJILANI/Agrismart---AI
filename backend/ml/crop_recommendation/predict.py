from typing import Any, Dict, List, Optional
import joblib
import pandas as pd

from ml.utils.registry import ModelNotTrainedError, REGISTRY_DIR

CROP_MODEL_PATH = REGISTRY_DIR / "crop_recommendation_model.joblib"

_CROP_BUNDLE: Optional[dict] = None

# Agronomic metadata strictly for the 22 validated crops in Crop_recommendation.csv
CROP_AGRONOMY: Dict[str, Dict[str, Any]] = {
    "rice": {"seasons": ["Kharif", "Rabi"], "water": "High (1000–1400 mm)", "fert": "NPK 120:60:40 kg/ha", "cond": "20–35°C, pH 5.5–7.0, standing water/clayey loam"},
    "maize": {"seasons": ["Kharif", "Rabi"], "water": "Moderate (500–800 mm)", "fert": "NPK 120:60:40 kg/ha", "cond": "18–30°C, pH 5.8–7.2, well-drained loam"},
    "chickpea": {"seasons": ["Rabi"], "water": "Low (350–450 mm)", "fert": "NPK 20:40:20 kg/ha + Rhizobium", "cond": "15–25°C, pH 6.0–7.5, cool dry season"},
    "kidneybeans": {"seasons": ["Kharif", "Rabi"], "water": "Moderate (400–600 mm)", "fert": "NPK 40:60:30 kg/ha", "cond": "18–26°C, pH 5.5–6.8"},
    "pigeonpeas": {"seasons": ["Kharif"], "water": "Low–Moderate (600–800 mm)", "fert": "NPK 25:50:25 kg/ha", "cond": "25–35°C, pH 5.5–7.5, deep well-drained soil"},
    "mothbeans": {"seasons": ["Kharif"], "water": "Very Low (250–400 mm)", "fert": "NPK 15:30:15 kg/ha", "cond": "25–38°C, arid sandy loam"},
    "mungbean": {"seasons": ["Kharif", "Zaid"], "water": "Low–Moderate (350–500 mm)", "fert": "NPK 20:40:20 kg/ha", "cond": "25–35°C, pH 6.2–7.5"},
    "blackgram": {"seasons": ["Kharif", "Rabi"], "water": "Low–Moderate (400–550 mm)", "fert": "NPK 20:40:20 kg/ha", "cond": "25–35°C, pH 6.0–7.5"},
    "lentil": {"seasons": ["Rabi"], "water": "Low (300–400 mm)", "fert": "NPK 20:40:20 kg/ha", "cond": "15–25°C, pH 6.0–7.5"},
    "pomegranate": {"seasons": ["Whole Year", "Kharif"], "water": "Low–Moderate (500–700 mm)", "fert": "FYM + NPK 600:200:200 g/tree", "cond": "20–35°C, semi-arid well-drained soil"},
    "banana": {"seasons": ["Whole Year"], "water": "High (1200–1800 mm)", "fert": "NPK 200:100:300 g/plant", "cond": "22–34°C, high humidity, rich loam"},
    "mango": {"seasons": ["Whole Year"], "water": "Moderate (750–1200 mm)", "fert": "NPK 1000:500:1000 g/mature tree", "cond": "24–36°C, frost-free tropical/subtropical"},
    "grapes": {"seasons": ["Whole Year", "Rabi"], "water": "Moderate (600–800 mm)", "fert": "Balanced NPK + micronutrients", "cond": "18–32°C, well-drained sandy loam"},
    "watermelon": {"seasons": ["Zaid", "Summer"], "water": "Moderate (400–600 mm)", "fert": "NPK 80:50:50 kg/ha", "cond": "24–35°C, warm sunny weather, sandy loam"},
    "muskmelon": {"seasons": ["Zaid", "Summer"], "water": "Moderate (400–550 mm)", "fert": "NPK 80:50:50 kg/ha", "cond": "24–35°C, warm dry ripening"},
    "apple": {"seasons": ["Whole Year", "Rabi"], "water": "Moderate (800–1000 mm)", "fert": "FYM + NPK per tree age", "cond": "10–24°C, temperate chilling hours"},
    "orange": {"seasons": ["Whole Year"], "water": "Moderate (900–1100 mm)", "fert": "NPK 600:200:300 g/tree + Zn", "cond": "18–32°C, well-drained deep loam"},
    "papaya": {"seasons": ["Whole Year"], "water": "Moderate–High (1000–1400 mm)", "fert": "NPK 200:200:400 g/plant/year", "cond": "22–35°C, frost-free, no waterlogging"},
    "coconut": {"seasons": ["Whole Year"], "water": "High (1300–2000 mm)", "fert": "NPK 500:320:1200 g/palm/year", "cond": "24–34°C, humid coastal/tropical"},
    "cotton": {"seasons": ["Kharif"], "water": "Moderate (600–900 mm)", "fert": "NPK 100:50:50 kg/ha", "cond": "22–35°C, black cotton or deep alluvial soil"},
    "jute": {"seasons": ["Kharif"], "water": "High (1200–1600 mm)", "fert": "NPK 60:30:30 kg/ha", "cond": "24–37°C, high humidity, alluvial soil"},
    "coffee": {"seasons": ["Whole Year"], "water": "High (1500–2200 mm)", "fert": "NPK 160:120:160 kg/ha", "cond": "15–28°C, shaded hilly terrain, pH 5.5–6.5"},
}


def load_crop_model() -> None:
    global _CROP_BUNDLE
    if CROP_MODEL_PATH.exists():
        _CROP_BUNDLE = joblib.load(CROP_MODEL_PATH)


def predict_top_crops(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    temperature: float,
    humidity: float,
    ph: float,
    rainfall: float,
    location: str,
    season: str,
) -> Dict[str, Any]:
    if _CROP_BUNDLE is None:
        load_crop_model()
    if _CROP_BUNDLE is None:
        raise ModelNotTrainedError(
            "Crop recommendation ML model is not trained yet. Run ml/crop_recommendation/train.py."
        )

    pipeline = _CROP_BUNDLE["pipeline"]
    features = _CROP_BUNDLE["features"]
    version = _CROP_BUNDLE["version"]

    X_df = pd.DataFrame(
        [[nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]],
        columns=features,
    )
    probs = pipeline.predict_proba(X_df)[0]
    classes = list(pipeline.classes_)

    ranked = sorted(zip(classes, probs), key=lambda pair: pair[1], reverse=True)
    # Location and season awareness layer applied strictly across validated model classes
    season_norm = season.strip().lower()
    scored = []
    for crop_name, prob in ranked:
        meta = CROP_AGRONOMY.get(crop_name.lower(), {})
        crop_seasons = [s.lower() for s in meta.get("seasons", ["Whole Year"])]
        season_match = (
            "whole year" in crop_seasons
            or season_norm == "whole year"
            or any(season_norm in cs or cs in season_norm for cs in crop_seasons)
        )
        adjusted = float(prob) * (1.15 if season_match else 0.85)
        scored.append((crop_name, float(prob), adjusted, season_match, meta))

    scored.sort(key=lambda x: x[2], reverse=True)
    top5 = scored[:5]

    recommendations: List[Dict[str, Any]] = []
    for crop_name, raw_prob, adjusted, season_match, meta in top5:
        recommendations.append({
            "crop_name": crop_name,
            "suitability_score": round(min(1.0, raw_prob if raw_prob > 0.01 else adjusted), 4),
            "expected_growing_conditions": meta.get("cond", "Refer to local agronomic guide"),
            "recommended_sowing_season": ", ".join(meta.get("seasons", [season])),
            "water_requirements": meta.get("water", "Moderate"),
            "fertilizer_requirements": meta.get("fert", "Balanced NPK based on soil test"),
            "region_season_fit": (
                f"Matches {season} season in {location}"
                if season_match
                else f"Typically suited for {', '.join(meta.get('seasons', []))} (outside {season})"
            ),
        })

    return {
        "recommendations": recommendations,
        "model_version": version,
        "validated_scope_note": f"Predictions constrained to {len(classes)} validated crops in the trained model.",
    }
