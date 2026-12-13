import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional
import numpy as np

from ml.disease_detection.knowledge_base import parse_class_details
from ml.disease_detection.preprocessing import validate_and_preprocess_image
from ml.utils.registry import ModelNotTrainedError

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).resolve().parent / "model"
ONNX_PATH = MODEL_DIR / "disease_mobilenetv2.onnx"
PT_PATH = MODEL_DIR / "disease_mobilenetv2.pt"
CLASS_MAPPING_PATH = MODEL_DIR / "class_mapping.json"
CONFIDENCE_THRESHOLD = 0.55

_IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

_ONNX_SESSION: Any = None
_TORCH_MODEL: Any = None
_CACHED_CLASSES: list[str] = []
_CACHED_VERSION: str = ""
_BACKEND_MODE: str = ""


def _prepare_nchw_input(rgb_224: np.ndarray) -> np.ndarray:
    arr = rgb_224.astype(np.float32) / 255.0
    arr = (arr - _IMAGENET_MEAN) / _IMAGENET_STD
    return np.transpose(arr, (2, 0, 1))[np.newaxis, ...].astype(np.float32)


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def load_disease_model() -> bool:
    global _ONNX_SESSION, _TORCH_MODEL, _CACHED_CLASSES, _CACHED_VERSION, _BACKEND_MODE
    if _ONNX_SESSION is not None or _TORCH_MODEL is not None:
        return True

    # 1. Prefer ONNX Runtime CPU inference for low memory (<512 MB RAM environments like Render)
    if ONNX_PATH.exists() and ONNX_PATH.stat().st_size > 0 and CLASS_MAPPING_PATH.exists():
        try:
            import onnxruntime as ort

            with open(CLASS_MAPPING_PATH, "r", encoding="utf-8") as f:
                mapping = json.load(f)
            classes = mapping.get("class_names") or []
            if not classes:
                raise ValueError("class_mapping.json has empty class_names")

            sess_opts = ort.SessionOptions()
            sess_opts.intra_op_num_threads = 1
            sess_opts.inter_op_num_threads = 1
            sess_opts.enable_mem_pattern = False
            _ONNX_SESSION = ort.InferenceSession(
                str(ONNX_PATH),
                sess_options=sess_opts,
                providers=["CPUExecutionProvider"],
            )
            _CACHED_CLASSES = classes
            _CACHED_VERSION = mapping.get("version", "v1.1")
            _BACKEND_MODE = "onnxruntime-cpu"
            logger.info(
                "Loaded ONNX plant disease model %s (%d classes) from %s",
                _CACHED_VERSION,
                len(classes),
                ONNX_PATH,
            )
            return True
        except Exception as exc:
            logger.warning("ONNX Runtime load failed (%s); falling back to PyTorch if available.", exc)
            _ONNX_SESSION = None

    # 2. Fallback to PyTorch CPU inference (lazy import avoids loading torch unless needed)
    if not PT_PATH.exists() or PT_PATH.stat().st_size == 0:
        logger.warning("Plant disease model artifact not found at %s or %s", ONNX_PATH, PT_PATH)
        return False

    try:
        import torch
        import torch.nn as nn
        from torchvision import models

        torch.set_num_threads(1)
        ckpt = torch.load(PT_PATH, map_location="cpu", weights_only=False)
        classes = ckpt.get("class_names") or []
        if not classes and CLASS_MAPPING_PATH.exists():
            with open(CLASS_MAPPING_PATH, "r", encoding="utf-8") as f:
                classes = json.load(f).get("class_names", [])

        if not classes:
            logger.error("Plant disease checkpoint %s is missing class_names.", PT_PATH)
            return False

        model = models.mobilenet_v2(weights=None)
        model.classifier[1] = nn.Linear(model.last_channel, len(classes))
        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        _TORCH_MODEL = model
        _CACHED_CLASSES = classes
        _CACHED_VERSION = ckpt.get("version", "v1.0")
        _BACKEND_MODE = "pytorch-cpu"
        logger.info(
            "Loaded PyTorch plant disease model %s (%d classes) from %s",
            _CACHED_VERSION,
            len(classes),
            PT_PATH,
        )
        return True
    except ImportError:
        logger.error("Neither onnxruntime nor torch is installed for disease inference.")
        return False


def predict_plant_disease(image_bytes: bytes) -> Dict[str, Any]:
    if _ONNX_SESSION is None and _TORCH_MODEL is None:
        load_disease_model()
    if _ONNX_SESSION is None and _TORCH_MODEL is None:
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

    x = _prepare_nchw_input(rgb_224)
    if _ONNX_SESSION is not None:
        logits = _ONNX_SESSION.run(["logits"], {"input": x})[0][0]
    else:
        import torch

        with torch.inference_mode():
            logits = _TORCH_MODEL(torch.from_numpy(x)).numpy()[0]

    probs = _softmax(logits)
    top_idx = int(np.argmax(probs))
    confidence = float(probs[top_idx])
    predicted_label = _CACHED_CLASSES[top_idx]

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
