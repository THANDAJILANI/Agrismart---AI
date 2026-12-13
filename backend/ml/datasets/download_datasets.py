"""
Downloads genuine, publicly available agricultural datasets from their original sources.
Never fabricates or substitutes synthetic data if a download fails.
"""

import shutil
import subprocess
from pathlib import Path
import urllib.request
import zipfile

RAW_DIR = Path(__file__).resolve().parent / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def _try_kagglehub_copy(slug: str, dest_dir: Path, target_filename: str | None = None) -> bool:
    try:
        import kagglehub

        path = Path(kagglehub.dataset_download(slug))
        dest_dir.mkdir(parents=True, exist_ok=True)
        csv_files = list(path.rglob("*.csv"))
        if csv_files and target_filename:
            shutil.copy2(csv_files[0], dest_dir / target_filename)
            print(f"[OK] Downloaded {slug} -> {dest_dir / target_filename}")
            return True
        if path.is_dir():
            for item in path.iterdir():
                target = dest_dir / item.name
                if item.is_dir():
                    shutil.copytree(item, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, target)
            print(f"[OK] Downloaded {slug} -> {dest_dir}")
            return True
    except Exception as exc:
        print(f"[WARN] kagglehub download failed for {slug}: {exc}")
    return False


def download_plant_disease():
    dest = RAW_DIR / "plant_disease"
    if (dest / "train").exists() and any((dest / "train").iterdir()):
        print(f"[SKIP] Plant disease dataset already present at {dest}")
        return
    dest.mkdir(parents=True, exist_ok=True)
    # 1. Try official PlantDoc GitHub repository
    zip_url = "https://github.com/pratikkayal/PlantDoc-Dataset/archive/refs/heads/master.zip"
    zip_path = RAW_DIR / "plantdoc.zip"
    try:
        print("Downloading PlantDoc-Dataset from GitHub...")
        urllib.request.urlretrieve(zip_url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(RAW_DIR / "_tmp_plantdoc")
        extracted = RAW_DIR / "_tmp_plantdoc" / "PlantDoc-Dataset-master"
        for split in ("train", "test"):
            if (extracted / split).exists():
                shutil.copytree(extracted / split, dest / split, dirs_exist_ok=True)
        shutil.rmtree(RAW_DIR / "_tmp_plantdoc", ignore_errors=True)
        zip_path.unlink(missing_ok=True)
        print(f"[OK] PlantDoc-Dataset extracted to {dest}")
        return
    except Exception as exc:
        print(f"[WARN] PlantDoc GitHub download failed: {exc}")

    # 2. Fallback to Kaggle PlantVillage
    if _try_kagglehub_copy("emmarex/plantdisease", dest):
        return

    raise RuntimeError(
        "Failed to download PlantDoc or PlantVillage dataset. "
        "Clone https://github.com/pratikkayal/PlantDoc-Dataset into ml/datasets/raw/plant_disease/ manually."
    )


def download_crop_recommendation():
    dest = RAW_DIR / "crop_recommendation"
    target = dest / "Crop_recommendation.csv"
    if target.exists():
        print(f"[SKIP] {target} already present.")
        return
    if _try_kagglehub_copy("atharvaingle/crop-recommendation-dataset", dest, "Crop_recommendation.csv"):
        return
    raise RuntimeError(
        "Failed to download Crop Recommendation dataset (atharvaingle/crop-recommendation-dataset). "
        "Check internet/Kaggle credentials and place Crop_recommendation.csv in ml/datasets/raw/crop_recommendation/."
    )


def download_soil_fertility():
    dest = RAW_DIR / "soil_analysis"
    target = dest / "soil_fertility.csv"
    dest.mkdir(parents=True, exist_ok=True)
    urls = [
        "https://raw.githubusercontent.com/guptahardik17/Soil-Fertility-Prediction/master/data.csv",
        "https://raw.githubusercontent.com/guptahardik17/Soil-Fertility-Prediction/main/data.csv",
    ]
    for url in urls:
        try:
            urllib.request.urlretrieve(url, target)
            if target.exists() and target.stat().st_size > 1000:
                print(f"[OK] Downloaded Soil Fertility dataset -> {target}")
                return
        except Exception as exc:
            print(f"[WARN] Soil dataset URL failed ({url}): {exc}")

    for slug in ["rahuljaisy/soil-fertility-dataset"]:
        if _try_kagglehub_copy(slug, dest, "soil_fertility.csv"):
            return
    raise RuntimeError(
        "Failed to download Soil Fertility dataset. "
        "Place a real soil fertility CSV at ml/datasets/raw/soil_analysis/soil_fertility.csv."
    )


def download_yield_prediction():
    dest = RAW_DIR / "yield_prediction"
    target = dest / "crop_yield.csv"
    if target.exists():
        print(f"[SKIP] {target} already present.")
        return
    for slug in ["akshatgupta7/crop-yield-in-indian-states-dataset", "patelris/crop-yield-prediction-dataset"]:
        if _try_kagglehub_copy(slug, dest, "crop_yield.csv"):
            return
    raise RuntimeError(
        "Failed to download Indian Crop Yield dataset. "
        "Place real crop_yield.csv from data.gov.in / Kaggle at ml/datasets/raw/yield_prediction/crop_yield.csv."
    )


def download_irrigation():
    dest = RAW_DIR / "irrigation"
    target = dest / "irrigation_data.csv"
    if target.exists() and target.stat().st_size > 500:
        print(f"[SKIP] {target} already present.")
        return
    dest.mkdir(parents=True, exist_ok=True)
    urls = [
        "https://raw.githubusercontent.com/Manasi2001/Smart-Irrigation-System/main/data.csv",
        "https://raw.githubusercontent.com/Manasi2001/Smart-Irrigation-System/master/data.csv",
        "https://raw.githubusercontent.com/atharva-khachane/smart-irrigation/main/Smart_irrigation_Train.csv",
        "https://raw.githubusercontent.com/atharva-khachane/smart-irrigation/master/Smart_irrigation_Train.csv",
    ]
    for url in urls:
        try:
            urllib.request.urlretrieve(url, target)
            if target.exists() and target.stat().st_size > 500:
                print(f"[OK] Downloaded Smart Irrigation dataset -> {target}")
                return
        except Exception as exc:
            print(f"[WARN] Irrigation URL failed ({url}): {exc}")

    for slug in ["harshilpatel355/smart-irrigation-system", "chaitanyakck/smart-agriculture-dataset"]:
        if _try_kagglehub_copy(slug, dest, "irrigation_data.csv"):
            return
    raise RuntimeError(
        "Failed to download Smart Irrigation dataset. "
        "Place real irrigation_data.csv at ml/datasets/raw/irrigation/irrigation_data.csv."
    )


if __name__ == "__main__":
    failures = []
    for fn in [
        download_crop_recommendation,
        download_soil_fertility,
        download_yield_prediction,
        download_irrigation,
        download_plant_disease,
    ]:
        try:
            fn()
        except Exception as err:
            failures.append(str(err))
            print(f"[ERROR] {err}")

    if failures:
        print("\nSome datasets could not be downloaded automatically:")
        for f in failures:
            print(" -", f)
        raise SystemExit(1)
    print("\nAll 5 real agricultural datasets downloaded successfully.")
