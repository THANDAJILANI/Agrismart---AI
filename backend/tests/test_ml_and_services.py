import asyncio
import io
from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.weather_service import fetch_live_weather
from ml.crop_recommendation.predict import predict_top_crops
from ml.disease_detection.predict import predict_plant_disease
from ml.disease_detection.preprocessing import InvalidLeafImageError
from ml.irrigation.predict import predict_irrigation_schedule
from ml.soil_analysis.predict import predict_soil_health
from ml.yield_prediction.predict import predict_crop_yield

client = TestClient(app)


def test_all_five_ml_models_loaded_in_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    models = res.json()["models"]
    for mod in [
        "disease_detection",
        "soil_analysis",
        "crop_recommendation",
        "yield_prediction",
        "irrigation",
    ]:
        assert models[mod]["loaded"] is True, f"{mod} not loaded"
        assert models[mod]["status"] == "ready"
        assert models[mod]["metrics"]


def test_disease_prediction_on_real_leaf_and_invalid_image():
    # Test real held-out test leaf image from PlantDoc
    sample_dir = Path(__file__).resolve().parent.parent / "ml" / "datasets" / "raw" / "plant_disease" / "test"
    sample_img = next(sample_dir.rglob("*.jpg"))
    pred = predict_plant_disease(sample_img.read_bytes())
    assert "disease_name" in pred
    assert "confidence_score" in pred
    assert "model_version" in pred

    # Test solid non-leaf image triggers uncertain result instead of random diagnosis
    buf = io.BytesIO()
    Image.new("RGB", (200, 200), color=(240, 240, 240)).save(buf, format="JPEG")
    uncertain = predict_plant_disease(buf.getvalue())
    assert uncertain["is_uncertain"] is True

    # Test invalid bytes rejected cleanly
    try:
        predict_plant_disease(b"not an image")
        assert False, "Expected InvalidLeafImageError"
    except InvalidLeafImageError:
        pass


def test_onnx_and_pytorch_disease_prediction_parity():
    import numpy as np
    import onnxruntime as ort
    import torch
    import torch.nn as nn
    from torchvision import models
    from ml.disease_detection.predict import CLASS_MAPPING_PATH, ONNX_PATH, PT_PATH, _prepare_nchw_input
    from ml.disease_detection.preprocessing import validate_and_preprocess_image

    assert ONNX_PATH.exists() and PT_PATH.exists() and CLASS_MAPPING_PATH.exists()

    sample_dir = Path(__file__).resolve().parent.parent / "ml" / "datasets" / "raw" / "plant_disease" / "test"
    sample_img = next(sample_dir.rglob("*.jpg"))
    rgb_224, _ = validate_and_preprocess_image(sample_img.read_bytes())
    x = _prepare_nchw_input(rgb_224)

    ckpt = torch.load(PT_PATH, map_location="cpu", weights_only=False)
    pt_model = models.mobilenet_v2(weights=None)
    pt_model.classifier[1] = nn.Linear(pt_model.last_channel, len(ckpt["class_names"]))
    pt_model.load_state_dict(ckpt["model_state_dict"])
    pt_model.eval()
    with torch.inference_mode():
        pt_logits = pt_model(torch.from_numpy(x)).numpy()

    session = ort.InferenceSession(str(ONNX_PATH), providers=["CPUExecutionProvider"])
    ort_logits = session.run(["logits"], {"input": x})[0]

    assert np.max(np.abs(pt_logits - ort_logits)) < 1e-4
    assert int(np.argmax(pt_logits)) == int(np.argmax(ort_logits))


def test_soil_analysis_ml_prediction():
    res = predict_soil_health(
        nitrogen=180,
        phosphorus=22,
        potassium=240,
        ph=6.8,
        moisture=32,
        temperature=26,
        electrical_conductivity=0.45,
        organic_carbon=0.75,
        soil_type="Loamy",
    )
    assert res["soil_health_class"]
    assert 0 <= res["soil_health_score"] <= 100
    assert res["model_version"]


def test_crop_recommendation_top5_within_scope():
    res = predict_top_crops(
        nitrogen=90,
        phosphorus=42,
        potassium=43,
        temperature=24.0,
        humidity=82.0,
        ph=6.5,
        rainfall=210.0,
        location="Andhra Pradesh",
        season="Kharif",
    )
    assert len(res["recommendations"]) == 5
    assert res["recommendations"][0]["crop_name"] == "rice"


def test_yield_prediction_ml_regression():
    res = predict_crop_yield(
        crop_type="Rice",
        state="Andhra Pradesh",
        district="Guntur",
        season="Kharif",
        cultivated_area=2.5,
        soil_parameters={"ph": 6.5, "nitrogen": 90},
        rainfall=950.0,
        temperature=27.0,
        irrigation_available=True,
        historical_yield=None,
    )
    assert res["expected_yield_per_hectare"] > 0
    assert res["total_expected_production"] > 0
    assert len(res["limitations"]) >= 1


def test_irrigation_ml_and_fao56():
    res = predict_irrigation_schedule(
        soil_moisture=20.0,
        soil_type="Loamy",
        crop_type="Cotton",
        growth_stage="Vegetative",
        temperature=32.0,
        humidity=55.0,
        rainfall_forecast=0.0,
        weather_conditions="Clear",
        farm_area=1.5,
    )
    assert isinstance(res["irrigation_required"], bool)
    assert res["fao56_et0_mm_day"] > 0
    assert res["fao56_etc_mm_day"] > 0


def test_live_weather_api():
    weather = asyncio.run(fetch_live_weather("Guntur, India"))
    assert "current" in weather
    assert "available" in weather
    if weather["available"]:
        assert len(weather["forecast_7day"]) >= 5
        assert "temperature" in weather["current"]
    else:
        assert weather["notice"]


def test_disease_dataset_layout_supports_plantvillage_and_plantdoc(tmp_path):
    from ml.disease_detection.train import _resolve_dataset_layout

    # PlantVillage nested wrapper layout
    pv_root = tmp_path / "pv"
    for cls in ("Tomato___Early_blight", "Tomato___healthy"):
        d = pv_root / "PlantVillage" / cls
        d.mkdir(parents=True)
        Image.new("RGB", (64, 64), color=(0, 128, 0)).save(d / "sample.jpg")

    tr, val, te, fmt = _resolve_dataset_layout(pv_root)
    assert "PlantVillage" in fmt
    assert tr == pv_root / "PlantVillage"
    assert val is None and te is None

    # PlantDoc train/test layout
    pd_root = tmp_path / "pd"
    for split in ("train", "test"):
        for cls in ("Apple Scab Leaf", "Apple leaf"):
            d = pd_root / split / cls
            d.mkdir(parents=True)
            Image.new("RGB", (64, 64), color=(0, 128, 0)).save(d / "sample.jpg")

    tr2, val2, te2, fmt2 = _resolve_dataset_layout(pd_root)
    assert "PlantDoc" in fmt2
    assert tr2 == pd_root / "train"
    assert te2 == pd_root / "test"
