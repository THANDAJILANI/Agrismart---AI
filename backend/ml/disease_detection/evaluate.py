from pathlib import Path
import json
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, classification_report, f1_score
from torch.utils.data import DataLoader
from torchvision import datasets, models

from ml.disease_detection.train import MODEL_PATH, build_transforms
from ml.utils.registry import DATASETS_DIR, ModelNotTrainedError


def evaluate_disease_model(test_dir: Path) -> dict:
    if not MODEL_PATH.exists():
        raise ModelNotTrainedError("Plant disease model has not been trained yet.")
    if not test_dir.exists():
        raise FileNotFoundError(f"Test dataset folder not found: {test_dir}")

    ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=False)
    class_names = ckpt["class_names"]

    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(model.last_channel, len(class_names))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    _, eval_tf = build_transforms()
    test_ds = datasets.ImageFolder(root=str(test_dir), transform=eval_tf)
    class_to_idx = {name: i for i, name in enumerate(class_names)}
    remapped = [
        (p, class_to_idx[test_ds.classes[c]])
        for p, c in test_ds.samples
        if test_ds.classes[c] in class_to_idx
    ]
    test_ds.samples = remapped
    test_ds.targets = [s[1] for s in remapped]
    loader = DataLoader(test_ds, batch_size=32, shuffle=False)

    preds, trues = [], []
    with torch.no_grad():
        for imgs, labels in loader:
            logits = model(imgs)
            preds.extend(torch.argmax(logits, dim=1).numpy())
            trues.extend(labels.numpy())

    return {
        "version": ckpt["version"],
        "accuracy": round(float(accuracy_score(trues, preds)), 4),
        "weighted_f1": round(float(f1_score(trues, preds, average="weighted")), 4),
        "report": classification_report(trues, preds, output_dict=True, zero_division=0),
    }


if __name__ == "__main__":
    res = evaluate_disease_model(DATASETS_DIR / "raw" / "plant_disease" / "test")
    print(json.dumps({k: v for k, v in res.items() if k != "report"}, indent=2))
