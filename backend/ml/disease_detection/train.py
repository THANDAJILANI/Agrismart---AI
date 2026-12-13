"""
Train a real deep learning plant disease classifier using PyTorch transfer learning (MobileNetV2)
on PlantDoc / PlantVillage real leaf image datasets.

Dataset Sources:
1. PlantDoc Dataset: https://github.com/pratikkayal/PlantDoc-Dataset
2. PlantVillage Dataset: https://www.kaggle.com/datasets/emmarex/plantdisease

Expected directory layout under ml/datasets/raw/plant_disease/:
  train/<class_name>/*.jpg
  test/<class_name>/*.jpg   (optional; if absent, train is stratified into train/val/test)
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

from ml.utils.registry import DATASETS_DIR, save_model_metadata

MODEL_DIR = Path(__file__).resolve().parent / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODEL_DIR / "disease_mobilenetv2.pt"
PROCESSED_DIR = DATASETS_DIR / "processed" / "plant_disease"


def _prepare_resized_cache(src_dir: Path, dst_dir: Path) -> Path:
    """Caches 256x256 RGB images locally to accelerate multi-epoch CPU transfer learning."""
    if dst_dir.exists() and any(dst_dir.iterdir()):
        return dst_dir
    print(f"Preprocessing & caching resized images from {src_dir} -> {dst_dir} ...")
    for cls_dir in sorted(p for p in src_dir.iterdir() if p.is_dir()):
        out_cls = dst_dir / cls_dir.name
        out_cls.mkdir(parents=True, exist_ok=True)
        for img_path in cls_dir.iterdir():
            if not img_path.is_file():
                continue
            out_file = out_cls / (img_path.stem + ".jpg")
            try:
                with Image.open(img_path) as im:
                    im.convert("RGB").resize((256, 256)).save(out_file, format="JPEG", quality=90)
            except Exception:
                continue
    return dst_dir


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


def train_disease_model(dataset_dir: Path, epochs: int = 8, batch_size: int = 32, lr: float = 3e-4):
    train_dir = dataset_dir / "train"
    test_dir = dataset_dir / "test"

    if not train_dir.exists():
        # Support flat class folders directly inside dataset_dir (e.g., PlantVillage)
        train_dir = dataset_dir

    if not any(p.is_dir() for p in train_dir.iterdir()):
        raise FileNotFoundError(
            f"No class subdirectories found in {train_dir}. Download PlantDoc or PlantVillage first."
        )

    train_dir = _prepare_resized_cache(train_dir, PROCESSED_DIR / "train")
    if test_dir.exists() and any(p.is_dir() for p in test_dir.iterdir()):
        test_dir = _prepare_resized_cache(test_dir, PROCESSED_DIR / "test")

    train_tf, eval_tf = build_transforms()
    full_dataset = datasets.ImageFolder(root=str(train_dir), transform=train_tf)
    eval_dataset = datasets.ImageFolder(root=str(train_dir), transform=eval_tf)
    class_names = full_dataset.classes
    targets = np.array(full_dataset.targets)
    indices = np.arange(len(full_dataset))

    if test_dir.exists() and any(p.is_dir() for p in test_dir.iterdir()):
        train_idx, val_idx = train_test_split(
            indices, test_size=0.2, stratify=targets, random_state=42
        )
        raw_test_ds = datasets.ImageFolder(root=str(test_dir), transform=eval_tf)
        # Align test dataset class indices to train class_to_idx by folder name
        remapped_samples = [
            (path, full_dataset.class_to_idx[raw_test_ds.classes[cls_idx]])
            for path, cls_idx in raw_test_ds.samples
            if raw_test_ds.classes[cls_idx] in full_dataset.class_to_idx
        ]
        raw_test_ds.samples = remapped_samples
        raw_test_ds.targets = [s[1] for s in remapped_samples]
        test_ds = raw_test_ds
    else:
        train_idx, temp_idx = train_test_split(
            indices, test_size=0.30, stratify=targets, random_state=42
        )
        val_idx, test_idx = train_test_split(
            temp_idx, test_size=0.50, stratify=targets[temp_idx], random_state=42
        )
        test_ds = Subset(eval_dataset, test_idx)

    train_ds = Subset(full_dataset, train_idx)
    val_ds = Subset(eval_dataset, val_idx)

    # Class weights for imbalanced classes
    train_targets = targets[train_idx]
    class_counts = np.bincount(train_targets, minlength=len(class_names)).astype(np.float32)
    class_counts = np.maximum(class_counts, 1.0)
    weights = torch.tensor(class_counts.sum() / (len(class_names) * class_counts), dtype=torch.float32)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V1)
    # Freeze early ImageNet feature layers and fine-tune top semantic blocks + classifier head
    for param in model.features[:14].parameters():
        param.requires_grad = False
    model.classifier[1] = nn.Linear(model.last_channel, len(class_names))
    model = model.to(device)

    criterion = nn.CrossEntropyLoss(weight=weights.to(device))
    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr, weight_decay=1e-4)

    best_val_acc = 0.0
    best_state = None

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

        val_acc = accuracy_score(val_true, val_preds)
        print(f"Epoch {epoch}/{epochs} | Train Loss: {running_loss / len(train_ds):.4f} | Val Acc: {val_acc:.4f}")
        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            best_state = {k: v.cpu() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    # Evaluate on held-out test set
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

    version = f"v1.0-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}"
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "class_names": class_names,
            "architecture": "mobilenet_v2",
            "version": version,
        },
        MODEL_PATH,
    )

    metrics = {
        "val_accuracy": round(float(best_val_acc), 4),
        "test_accuracy": round(test_acc, 4),
        "test_weighted_f1": round(test_f1, 4),
        "num_classes": len(class_names),
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "test_samples": len(test_ds),
    }

    save_model_metadata(
        "disease_detection",
        {
            "version": version,
            "algorithm": "PyTorch MobileNetV2 Transfer Learning",
            "dataset": str(dataset_dir.name),
            "model_path": str(MODEL_PATH),
            "class_names": class_names,
            "metrics": metrics,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    print("Saved trained plant disease model:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DATASETS_DIR / "raw" / "plant_disease",
    )
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    train_disease_model(args.dataset_dir, epochs=args.epochs, batch_size=args.batch_size)
