"""
Train a real deep learning plant disease classifier using PyTorch transfer learning (MobileNetV2)
on PlantDoc and/or PlantVillage real leaf image datasets.

Supported Dataset Folder Structures:
1. PlantDoc Dataset (https://github.com/pratikkayal/PlantDoc-Dataset):
     ml/datasets/raw/plant_disease/train/<class_name>/*.jpg
     ml/datasets/raw/plant_disease/test/<class_name>/*.jpg
2. PlantVillage Dataset (https://www.kaggle.com/datasets/emmarex/plantdisease):
     ml/datasets/raw/plant_disease/<class_name>/*.jpg
     OR nested: ml/datasets/raw/plant_disease/PlantVillage/<class_name>/*.jpg
     OR nested: ml/datasets/raw/plant_disease/color/<class_name>/*.jpg
"""

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

from ml.utils.registry import DATASETS_DIR, REGISTRY_DIR, save_model_metadata

MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODEL_DIR / "disease_mobilenetv2.pt"
CLASS_MAPPING_PATH = MODEL_DIR / "class_mapping.json"
CONFUSION_MATRIX_PATH = REGISTRY_DIR / "disease_detection_confusion_matrix.json"
PROCESSED_DIR = DATASETS_DIR / "processed" / "plant_disease"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _has_class_images(folder: Path) -> bool:
    if not folder.exists() or not folder.is_dir():
        return False
    for sub in folder.iterdir():
        if sub.is_dir() and any(f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS for f in sub.iterdir()):
            return True
    return False


def _resolve_dataset_layout(dataset_dir: Path) -> Tuple[Path, Optional[Path], Optional[Path], str]:
    """
    Detects PlantDoc (train/test/val) or PlantVillage (flat or nested PlantVillage/color) layout.
    Returns: (train_root, val_root, test_root, detected_format)
    """
    if not dataset_dir.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {dataset_dir}. "
            "Run 'python -m ml.datasets.download_datasets' or place PlantDoc/PlantVillage under ml/datasets/raw/plant_disease/."
        )

    # 1. PlantDoc / split layout: train/ + optional val/valid/ + optional test/
    if _has_class_images(dataset_dir / "train"):
        val_dir = None
        for candidate in ("val", "valid", "validation"):
            if _has_class_images(dataset_dir / candidate):
                val_dir = dataset_dir / candidate
                break
        test_dir = (dataset_dir / "test") if _has_class_images(dataset_dir / "test") else None
        return dataset_dir / "train", val_dir, test_dir, "PlantDoc / Split Layout"

    # 2. Direct PlantVillage class folders under dataset_dir
    if _has_class_images(dataset_dir):
        return dataset_dir, None, None, "PlantVillage Flat Layout"

    # 3. Nested PlantVillage wrapper directories (e.g., PlantVillage/, color/, plantvillage dataset/color/)
    for nested_name in ("PlantVillage", "plantvillage", "color", "segmented", "plantvillage dataset/color"):
        candidate = dataset_dir / nested_name
        if _has_class_images(candidate):
            return candidate, None, None, f"PlantVillage Nested Layout ({nested_name})"

    raise FileNotFoundError(
        f"No valid class folders with leaf images found under {dataset_dir}. "
        "Expected train/<class>/*.jpg (PlantDoc) or <class>/*.jpg / PlantVillage/<class>/*.jpg (PlantVillage)."
    )


def _validate_and_cache_split(src_dir: Path, dst_dir: Path, split_label: str) -> Tuple[Path, Dict[str, int], int]:
    """
    Validates every class folder and image file before training, and caches collision-safe
    256x256 RGB JPEGs to prevent data corruption or filename stem collisions across formats.
    """
    class_counts: Dict[str, int] = {}
    corrupted_count = 0

    for cls_dir in sorted(p for p in src_dir.iterdir() if p.is_dir()):
        valid_files = []
        for img_path in sorted(cls_dir.iterdir()):
            if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            try:
                with Image.open(img_path) as im:
                    im.verify()
                valid_files.append(img_path)
            except Exception:
                corrupted_count += 1

        if valid_files:
            class_counts[cls_dir.name] = len(valid_files)
            out_cls = dst_dir / cls_dir.name
            out_cls.mkdir(parents=True, exist_ok=True)
            for idx, img_path in enumerate(valid_files):
                # Collision-safe deterministic name preserves distinct images with matching stems
                digest = hashlib.md5(str(img_path).encode("utf-8")).hexdigest()[:8]
                out_file = out_cls / f"{img_path.stem}_{digest}_{idx:04d}.jpg"
                if not out_file.exists():
                    with Image.open(img_path) as im:
                        im.convert("RGB").resize((256, 256)).save(out_file, format="JPEG", quality=90)

    total_images = sum(class_counts.values())
    print(
        f"[Dataset Validation - {split_label}] Classes: {len(class_counts)}, "
        f"Valid Images: {total_images}, Skipped/Corrupted: {corrupted_count}"
    )

    if len(class_counts) < 2:
        raise ValueError(f"Split '{split_label}' must have at least 2 disease/crop classes (found {len(class_counts)}).")
    if total_images < 30:
        raise ValueError(f"Split '{split_label}' has only {total_images} images; too small for reliable training.")

    return dst_dir, class_counts, corrupted_count


def build_transforms():
    train_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, eval_tf


def _validate_saved_checkpoint(ckpt_path: Path, expected_num_classes: int) -> None:
    """Loads candidate checkpoint into a fresh MobileNetV2 and verifies forward-pass shape."""
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    classes = ckpt.get("class_names", [])
    if len(classes) != expected_num_classes:
        raise RuntimeError(f"Checkpoint class count mismatch: {len(classes)} != {expected_num_classes}")
    check_model = models.mobilenet_v2(weights=None)
    check_model.classifier[1] = nn.Linear(check_model.last_channel, len(classes))
    check_model.load_state_dict(ckpt["model_state_dict"])
    check_model.eval()
    with torch.no_grad():
        out = check_model(torch.zeros((1, 3, 224, 224)))
    if out.shape != (1, expected_num_classes):
        raise RuntimeError(f"Unexpected forward output shape: {out.shape}")


def train_disease_model(dataset_dir: Path, epochs: int = 8, batch_size: int = 32, lr: float = 3e-4):
    raw_train_dir, raw_val_dir, raw_test_dir, layout_name = _resolve_dataset_layout(dataset_dir)
    print(f"Detected dataset structure: {layout_name} ({raw_train_dir})")

    layout_tag = hashlib.md5(str(raw_train_dir.resolve()).encode("utf-8")).hexdigest()[:8]
    cache_root = PROCESSED_DIR / layout_tag

    train_cache, train_counts, _ = _validate_and_cache_split(raw_train_dir, cache_root / "train", "train")

    val_cache: Optional[Path] = None
    if raw_val_dir is not None:
        val_cache, _, _ = _validate_and_cache_split(raw_val_dir, cache_root / "val", "val")

    test_cache: Optional[Path] = None
    if raw_test_dir is not None:
        test_cache, _, _ = _validate_and_cache_split(raw_test_dir, cache_root / "test", "test")

    train_tf, eval_tf = build_transforms()
    full_dataset = datasets.ImageFolder(root=str(train_cache), transform=train_tf)
    eval_dataset = datasets.ImageFolder(root=str(train_cache), transform=eval_tf)
    class_names = full_dataset.classes
    targets = np.array(full_dataset.targets)
    indices = np.arange(len(full_dataset))

    # Leakage-free stratified split
    if val_cache is not None and test_cache is not None:
        train_ds = full_dataset
        val_ds = datasets.ImageFolder(root=str(val_cache), transform=eval_tf)
        raw_test_ds = datasets.ImageFolder(root=str(test_cache), transform=eval_tf)
        train_idx = indices
    elif test_cache is not None:
        train_idx, val_idx = train_test_split(indices, test_size=0.2, stratify=targets, random_state=42)
        train_ds = Subset(full_dataset, train_idx)
        val_ds = Subset(eval_dataset, val_idx)
        raw_test_ds = datasets.ImageFolder(root=str(test_cache), transform=eval_tf)
    else:
        train_idx, temp_idx = train_test_split(indices, test_size=0.30, stratify=targets, random_state=42)
        val_idx, test_idx = train_test_split(temp_idx, test_size=0.50, stratify=targets[temp_idx], random_state=42)
        train_ds = Subset(full_dataset, train_idx)
        val_ds = Subset(eval_dataset, val_idx)
        raw_test_ds = None
        test_ds = Subset(eval_dataset, test_idx)

    if raw_test_ds is not None:
        remapped_samples = [
            (path, full_dataset.class_to_idx[raw_test_ds.classes[cls_idx]])
            for path, cls_idx in raw_test_ds.samples
            if raw_test_ds.classes[cls_idx] in full_dataset.class_to_idx
        ]
        raw_test_ds.samples = remapped_samples
        raw_test_ds.targets = [s[1] for s in remapped_samples]
        test_ds = raw_test_ds

    # Class weights for imbalanced classes (computed strictly from training split)
    train_targets = targets[train_idx]
    class_counts = np.bincount(train_targets, minlength=len(class_names)).astype(np.float32)
    class_counts = np.maximum(class_counts, 1.0)
    weights = torch.tensor(class_counts.sum() / (len(class_names) * class_counts), dtype=torch.float32)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V1)
    for param in model.features[:14].parameters():
        param.requires_grad = False
    model.classifier[1] = nn.Linear(model.last_channel, len(class_names))
    model = model.to(device)

    criterion = nn.CrossEntropyLoss(weight=weights.to(device))
    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr, weight_decay=1e-4)

    best_val_acc = 0.0
    best_state = None
    history = []

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        for step, (imgs, labels) in enumerate(train_loader, start=1):
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * imgs.size(0)
            if step % 20 == 0 or step == len(train_loader):
                print(f"  Epoch {epoch}/{epochs} - Step {step}/{len(train_loader)}", flush=True)

        model.eval()
        val_preds, val_true = [], []
        with torch.no_grad():
            for imgs, labels in val_loader:
                logits = model(imgs.to(device))
                preds = torch.argmax(logits, dim=1).cpu().numpy()
                val_preds.extend(preds)
                val_true.extend(labels.numpy())

        epoch_loss = running_loss / len(train_ds)
        val_acc = float(accuracy_score(val_true, val_preds))
        history.append({"epoch": epoch, "train_loss": round(epoch_loss, 4), "val_accuracy": round(val_acc, 4)})
        print(f"Epoch {epoch}/{epochs} | Train Loss: {epoch_loss:.4f} | Val Acc: {val_acc:.4f}")
        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            best_state = {k: v.cpu() for k, v in model.state_dict().items()}

    # Do not overwrite an existing working model if training failed to beat random chance
    random_baseline = 1.0 / len(class_names)
    if best_state is None or best_val_acc <= random_baseline:
        raise RuntimeError(
            f"Candidate model did not pass validation threshold (best_val_acc={best_val_acc:.4f} <= random {random_baseline:.4f}). "
            "Existing model file (if any) was NOT overwritten."
        )

    model.load_state_dict(best_state)
    model.eval()
    test_preds, test_true = [], []
    with torch.no_grad():
        for imgs, labels in test_loader:
            logits = model(imgs.to(device))
            preds = torch.argmax(logits, dim=1).cpu().numpy()
            test_preds.extend(preds)
            test_true.extend(labels.numpy())

    test_acc = float(accuracy_score(test_true, test_preds))
    test_f1 = float(f1_score(test_true, test_preds, average="weighted"))
    cm = confusion_matrix(test_true, test_preds, labels=list(range(len(class_names))))
    cls_report = classification_report(
        test_true,
        test_preds,
        labels=list(range(len(class_names))),
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )

    version = f"v1.1-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"
    tmp_path = MODEL_PATH.with_suffix(".pt.tmp")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "class_names": class_names,
            "class_to_idx": full_dataset.class_to_idx,
            "architecture": "mobilenet_v2",
            "version": version,
        },
        tmp_path,
    )

    # Validate candidate checkpoint before atomic swap
    try:
        _validate_saved_checkpoint(tmp_path, len(class_names))
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    os.replace(tmp_path, MODEL_PATH)

    with open(CLASS_MAPPING_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "version": version,
                "class_names": class_names,
                "class_to_idx": full_dataset.class_to_idx,
                "idx_to_class": {str(v): k for k, v in full_dataset.class_to_idx.items()},
            },
            f,
            indent=2,
        )

    with open(CONFUSION_MATRIX_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "version": version,
                "class_names": class_names,
                "confusion_matrix": cm.tolist(),
                "classification_report": cls_report,
            },
            f,
            indent=2,
        )

    metrics = {
        "val_accuracy": round(float(best_val_acc), 4),
        "test_accuracy": round(test_acc, 4),
        "test_weighted_f1": round(test_f1, 4),
        "num_classes": len(class_names),
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "test_samples": len(test_ds),
        "confusion_matrix_path": str(CONFUSION_MATRIX_PATH),
    }

    save_model_metadata(
        "disease_detection",
        {
            "version": version,
            "algorithm": "PyTorch MobileNetV2 Transfer Learning",
            "dataset": layout_name,
            "model_path": str(MODEL_PATH),
            "class_mapping_path": str(CLASS_MAPPING_PATH),
            "confusion_matrix_path": str(CONFUSION_MATRIX_PATH),
            "class_names": class_names,
            "metrics": metrics,
            "history": history,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    try:
        from ml.disease_detection.export_onnx import export_to_onnx

        onnx_info = export_to_onnx()
        print("Exported ONNX inference artifact:", json.dumps(onnx_info, indent=2))
    except ImportError:
        print("Skipping ONNX export (install 'onnx' to export low-memory ONNX inference model).")
    print("Saved trained plant disease model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MobileNetV2 plant disease model on PlantDoc/PlantVillage.")
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DATASETS_DIR / "raw" / "plant_disease",
    )
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    train_disease_model(args.dataset_dir, epochs=args.epochs, batch_size=args.batch_size)
