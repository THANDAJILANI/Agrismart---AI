import json
from pathlib import Path
from typing import Any, Dict, Optional

ML_ROOT = Path(__file__).resolve().parent.parent
DATASETS_DIR = ML_ROOT / "datasets"
REGISTRY_DIR = ML_ROOT / "model_registry"
REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
DATASETS_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_ARTIFACTS = {
    "disease_detection": [
        ML_ROOT / "disease_detection" / "model" / "disease_mobilenetv2.onnx",
        ML_ROOT / "disease_detection" / "model" / "disease_mobilenetv2.pt",
    ],
    "soil_analysis": [REGISTRY_DIR / "soil_analysis_model.joblib"],
    "crop_recommendation": [REGISTRY_DIR / "crop_recommendation_model.joblib"],
    "yield_prediction": [REGISTRY_DIR / "yield_prediction_model.joblib"],
    "irrigation": [REGISTRY_DIR / "irrigation_model.joblib"],
}


class ModelNotTrainedError(RuntimeError):
    """Raised when an ML prediction is requested before its trained model artifact exists."""


def save_model_metadata(module_name: str, metadata: Dict[str, Any]) -> Path:
    meta_path = REGISTRY_DIR / f"{module_name}_metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    return meta_path


def load_model_metadata(module_name: str) -> Optional[Dict[str, Any]]:
    meta_path = REGISTRY_DIR / f"{module_name}_metadata.json"
    if not meta_path.exists():
        return None
    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_registry_status() -> Dict[str, Any]:
    status_map: Dict[str, Any] = {}
    for mod, candidate_paths in EXPECTED_ARTIFACTS.items():
        meta = load_model_metadata(mod)
        found_path = next((p for p in candidate_paths if p.exists() and p.stat().st_size > 0), None)
        artifact_exists = found_path is not None
        if meta is None or not artifact_exists:
            status_map[mod] = {
                "loaded": False,
                "status": "not_trained",
                "artifact_exists": artifact_exists,
                "artifact_path": str(candidate_paths[0]),
                "message": f"Model artifact for '{mod}' not found. Run ml/{mod}/train.py to train on real dataset.",
            }
        else:
            status_map[mod] = {
                "loaded": True,
                "status": "ready",
                "artifact_exists": True,
                "artifact_path": str(found_path),
                "version": meta.get("version"),
                "algorithm": meta.get("algorithm"),
                "dataset": meta.get("dataset"),
                "metrics": meta.get("metrics"),
                "trained_at": meta.get("trained_at"),
            }
    return status_map
