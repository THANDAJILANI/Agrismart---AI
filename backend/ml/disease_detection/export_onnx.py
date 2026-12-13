"""
Export the existing trained MobileNetV2 checkpoint (disease_mobilenetv2.pt)
to ONNX format (disease_mobilenetv2.onnx) for low-memory CPU inference on Render (512 MB RAM),
and verify numerical equivalence against PyTorch inference.
"""

import json
from pathlib import Path
import numpy as np
import onnxruntime as ort
import torch
import torch.nn as nn
from torchvision import models

MODEL_DIR = Path(__file__).resolve().parent / "model"
PT_PATH = MODEL_DIR / "disease_mobilenetv2.pt"
ONNX_PATH = MODEL_DIR / "disease_mobilenetv2.onnx"
CLASS_MAPPING_PATH = MODEL_DIR / "class_mapping.json"


def export_to_onnx() -> dict:
    if not PT_PATH.exists():
        raise FileNotFoundError(f"PyTorch checkpoint not found at {PT_PATH}")

    ckpt = torch.load(PT_PATH, map_location="cpu", weights_only=False)
    classes = ckpt["class_names"]
    version = ckpt.get("version", "v1.1")

    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(model.last_channel, len(classes))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    dummy_input = torch.randn(1, 3, 224, 224, dtype=torch.float32)

    tmp_onnx = ONNX_PATH.with_suffix(".onnx.tmp")
    with torch.inference_mode():
        torch.onnx.export(
            model,
            dummy_input,
            str(tmp_onnx),
            export_params=True,
            opset_version=17,
            do_constant_folding=True,
            input_names=["input"],
            output_names=["logits"],
            dynamic_axes={"input": {0: "batch_size"}, "logits": {0: "batch_size"}},
            dynamo=False,
        )
        pt_logits = model(dummy_input).numpy()

    # Verify ONNX model produces identical logits
    sess_opts = ort.SessionOptions()
    sess_opts.intra_op_num_threads = 1
    sess_opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(tmp_onnx), sess_options=sess_opts, providers=["CPUExecutionProvider"])
    ort_logits = session.run(["logits"], {"input": dummy_input.numpy()})[0]

    max_abs_diff = float(np.max(np.abs(pt_logits - ort_logits)))
    if max_abs_diff > 1e-3:
        tmp_onnx.unlink(missing_ok=True)
        raise RuntimeError(f"ONNX export numerical mismatch: max_abs_diff={max_abs_diff}")

    tmp_onnx.replace(ONNX_PATH)

    # Ensure class_mapping.json carries the version and 28-class mapping
    mapping = {
        "version": version,
        "class_names": classes,
        "class_to_idx": ckpt.get("class_to_idx") or {c: i for i, c in enumerate(classes)},
        "idx_to_class": {str(i): c for i, c in enumerate(classes)},
    }
    with open(CLASS_MAPPING_PATH, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2)

    return {
        "onnx_path": str(ONNX_PATH),
        "size_bytes": ONNX_PATH.stat().st_size,
        "version": version,
        "num_classes": len(classes),
        "max_abs_logit_diff": round(max_abs_diff, 8),
    }


if __name__ == "__main__":
    print(json.dumps(export_to_onnx(), indent=2))
