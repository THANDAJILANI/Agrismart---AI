import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional
import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

from ml.disease_detection.knowledge_base import parse_class_details
from ml.disease_detection.preprocessing import validate_and_preprocess_image
from ml.utils.registry import ModelNotTrainedError

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_PATH = MODEL_DIR / "disease_mobilenetv2.pt"
CLASS_MAPPING_PATH = MODEL_DIR / "class_mapping.json"
CONFIDENCE_THRESHOLD = 0.55

_CACHED_MODEL: Optional[torch.nn.Module] = None
_CACHED_CLASSES: list[str] = []
_CACHED_VERSION: str = ""

_EVAL_TRANSFORM = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def load_disease_model() -> bool:
    global _CACHED_MODEL, _CACHED_CLASSES, _CACHED_VERSION
    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size == 0:
        _CACHED_MODEL = None
        _CACHED_CLASSES = []
        logger.warning("Plant disease model artifact not found at %s", MODEL_PATH)
        return False

    ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=False)
    classes = ckpt.get("class_names") or []
    if not classes and CLASS_MAPPING_PATH.exists():
        with open(CLASS_MAPPING_PATH, "r", encoding="utf-8") as f:
            classes = json.load(f).get("class_names", [])

    if not classes:
        logger.error("Plant disease checkpoint %s is missing class_names.", MODEL_PATH)
        _CACHED_MODEL = None
        return False

    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(model.last_channel, len(classes))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    _CACHED_MODEL = model
    _CACHED_CLASSES = classes
    _CACHED_VERSION = ckpt.get("version", "v1.0")
    logger.info("Loaded plant disease model %s (%d classes) from %s", _CACHED_VERSION, len(classes), MODEL_PATH)
    return True


def predict_plant_disease(image_bytes: bytes) -> Dict[str, Any]:
    if _CACHED_MODEL is None:
        load_disease_model()
    if _CACHED_MODEL is None:
        raise ModelNotTrainedError(
            "Plant disease detection model is not trained yet. Run ml/disease_detection/train.py with PlantDoc/PlantVillage."
        )

    rgb_224, diagnostics = validate_and_preprocess_image(image_bytes)
    if diagnostics["is_unclear"]:
        return {
            "is_uncertain": True,
            "disease_name": "Uncertain Diagnosis",
            "confidence_score": 0.0,
            "affected_crop": "Unknown",
            "symptoms": [],
            "possible_causes": [],
            "preventive_measures": ["Capture a sharp, well-lit close-up photo of a single plant leaf."],
            "treatment_recommendations": [],
            "model_version": _CACHED_VERSION,
            "message": diagnostics["unclear_reason"],
            "image_diagnostics": diagnostics,
        }

    tensor = _EVAL_TRANSFORM(Image.fromarray(rgb_224)).unsqueeze(0)
    with torch.no_grad():
        logits = _CACHED_MODEL(tensor)
        probs = torch.softmax(logits, dim=1)[0]
        top_prob, top_idx = torch.max(probs, dim=0)

    confidence = float(top_prob.item())
    predicted_label = _CACHED_CLASSES[int(top_idx.item())]

    if confidence < CONFIDENCE_THRESHOLD:
        return {
            "is_uncertain": True,
            "disease_name": "Uncertain Diagnosis",
            "confidence_score": round(confidence, 4),
            "affected_crop": "Unknown",
            "symptoms": [],
            "possible_causes": [],
            "preventive_measures": [
                "Model confidence is below 55%. Retake a clearer photo focusing on the affected leaf area."
            ],
            "treatment_recommendations": [],
            "model_version": _CACHED_VERSION,
            "message": (
                f"Low prediction confidence ({confidence * 100:.1f}%). "
                "Instead of risking an inaccurate diagnosis, please upload a clearer leaf photo or consult a local agronomist."
            ),
            "image_diagnostics": diagnostics,
        }

    details = parse_class_details(predicted_label)
    return {
        "is_uncertain": False,
        "disease_name": details["disease_name"],
        "confidence_score": round(confidence, 4),
        "affected_crop": details["affected_crop"],
        "symptoms": details["symptoms"],
        "possible_causes": details["possible_causes"],
        "preventive_measures": details["preventive_measures"],
        "treatment_recommendations": details["treatment_recommendations"],
        "model_version": _CACHED_VERSION,
        "message": None,
        "image_diagnostics": diagnostics,
    }
