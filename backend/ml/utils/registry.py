import json
from pathlib import Path
from typing import Any, Dict, Optional

ML_ROOT = Path(__file__).resolve().parent.parent
DATASETS_DIR = ML_ROOT / "datasets"
REGISTRY_DIR = ML_ROOT / "model_registry"
REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
DATASETS_DIR.mkdir(parents=True, exist_ok=True)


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
    modules = [
        "disease_detection",
        "soil_analysis",
        "crop_recommendation",
        "yield_prediction",
        "irrigation",
    ]
    status_map: Dict[str, Any] = {}
    for mod in modules:
        meta = load_model_metadata(mod)
        if meta is None:
            status_map[mod] = {
                "loaded": False,
                "status": "not_trained",
                "message": f"Model artifact for '{mod}' not found. Run ml/{mod}/train.py to train on real dataset.",
            }
        else:
            status_map[mod] = {
                "loaded": True,
                "status": "ready",
                "version": meta.get("version"),
                "algorithm": meta.get("algorithm"),
                "dataset": meta.get("dataset"),
                "metrics": meta.get("metrics"),
                "trained_at": meta.get("trained_at"),
            }
    return status_map
