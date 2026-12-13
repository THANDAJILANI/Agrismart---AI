import base64
import io
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from PIL import Image
from pymongo.database import Database

from app.config import get_settings
from app.database import get_db
from app.schemas.schemas import (
    CropRecommendRequest,
    IrrigationRecommendRequest,
    SoilAnalysisRequest,
    YieldPredictRequest,
)
from app.security.auth import require_roles
from app.services.notification_service import create_notification
from app.services.weather_service import fetch_live_weather
from app.utils.mongo import parse_object_id, serialize_doc, utc_now

from ml.crop_recommendation.predict import predict_top_crops
from ml.disease_detection.predict import predict_plant_disease
from ml.disease_detection.preprocessing import InvalidLeafImageError
from ml.irrigation.predict import predict_irrigation_schedule
from ml.soil_analysis.predict import predict_soil_health
from ml.utils.registry import ModelNotTrainedError, get_registry_status
from ml.yield_prediction.predict import predict_crop_yield

router = APIRouter(prefix="/api", tags=["ML Predictions"])


def _verify_optional_farm(db: Database, farm_id: Optional[str], user_id):
    if not farm_id:
        return None
    oid = parse_object_id(farm_id, "farm_id")
    if not db.farms.find_one({"_id": oid, "user_id": user_id}):
        raise HTTPException(status_code=404, detail="Associated farm not found.")
    return oid


def _make_thumbnail_data_url(raw_bytes: bytes) -> str:
    try:
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        img.thumbnail((256, 256))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


@router.get("/models/status")
def model_status(current_user: dict = Depends(require_roles(["farmer", "admin"]))):
    return {"models": get_registry_status()}


@router.post("/disease/predict", status_code=status.HTTP_201_CREATED)
async def disease_predict(
    image: UploadFile = File(...),
    farm_id: Optional[str] = Form(default=None),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    settings = get_settings()
    if image.content_type not in {"image/jpeg", "image/png", "image/webp", "image/jpg"}:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or WebP images are supported.")

    raw_bytes = await image.read()
    if len(raw_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded image exceeds 8 MB size limit.")

    farm_oid = _verify_optional_farm(db, farm_id, current_user["_id"])

    try:
        prediction = predict_plant_disease(raw_bytes)
    except InvalidLeafImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    now = utc_now()
    record = {
        "user_id": current_user["_id"],
        "farm_id": farm_oid,
        "image_filename": image.filename or "leaf.jpg",
        "image_url": _make_thumbnail_data_url(raw_bytes),
        "is_uncertain": prediction["is_uncertain"],
        "disease_name": prediction["disease_name"],
        "confidence_score": prediction["confidence_score"],
        "affected_crop": prediction["affected_crop"],
        "symptoms": prediction["symptoms"],
        "possible_causes": prediction["possible_causes"],
        "preventive_measures": prediction["preventive_measures"],
        "treatment_recommendations": prediction["treatment_recommendations"],
        "model_version": prediction["model_version"],
        "message": prediction.get("message"),
        "created_at": now,
    }
    res = db.disease_predictions.insert_one(record)
    record["_id"] = res.inserted_id

    if not prediction["is_uncertain"] and "healthy" not in prediction["disease_name"].lower():
        create_notification(
            db,
            current_user["_id"],
            category="disease",
            title=f"Disease Alert: {prediction['disease_name']}",
            message=f"Detected with {prediction['confidence_score'] * 100:.1f}% confidence on {prediction['affected_crop']}.",
            severity="warning",
            related_id=str(res.inserted_id),
        )

    return serialize_doc(record)


@router.get("/disease/history")
def disease_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    query = {"user_id": current_user["_id"]}
    total = db.disease_predictions.count_documents(query)
    docs = list(db.disease_predictions.find(query).sort("created_at", -1).skip(skip).limit(limit))
    return {"items": [serialize_doc(d) for d in docs], "total": total}


@router.post("/soil/analyze", status_code=status.HTTP_201_CREATED)
def soil_analyze(
    payload: SoilAnalysisRequest,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    farm_oid = _verify_optional_farm(db, payload.farm_id, current_user["_id"])
    try:
        result = predict_soil_health(
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            ph=payload.ph,
            moisture=payload.moisture,
            temperature=payload.temperature,
            electrical_conductivity=payload.electrical_conductivity,
            organic_carbon=payload.organic_carbon,
            soil_type=payload.soil_type,
        )
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    doc = {
        **payload.model_dump(),
        "user_id": current_user["_id"],
        "farm_id": farm_oid,
        **result,
        "created_at": utc_now(),
    }
    res = db.soil_analyses.insert_one(doc)
    doc["_id"] = res.inserted_id

    if any("low" in d.lower() or "acidic" in d.lower() or "salinity" in d.lower() for d in result["nutrient_deficiencies"]):
        create_notification(
            db,
            current_user["_id"],
            category="soil",
            title="Soil Nutrient Deficiency Alert",
            message="; ".join(result["nutrient_deficiencies"]),
            severity="warning",
            related_id=str(res.inserted_id),
        )

    return serialize_doc(doc)


@router.post("/crop/recommend", status_code=status.HTTP_201_CREATED)
def crop_recommend(
    payload: CropRecommendRequest,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    farm_oid = _verify_optional_farm(db, payload.farm_id, current_user["_id"])
    try:
        result = predict_top_crops(
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            temperature=payload.temperature,
            humidity=payload.humidity,
            ph=payload.ph,
            rainfall=payload.rainfall,
            location=payload.location,
            season=payload.season,
        )
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    doc = {
        **payload.model_dump(),
        "user_id": current_user["_id"],
        "farm_id": farm_oid,
        **result,
        "created_at": utc_now(),
    }
    res = db.crop_recommendations.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_doc(doc)


@router.post("/yield/predict", status_code=status.HTTP_201_CREATED)
def yield_predict(
    payload: YieldPredictRequest,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    farm_oid = _verify_optional_farm(db, payload.farm_id, current_user["_id"])
    try:
        result = predict_crop_yield(
            crop_type=payload.crop_type,
            state=payload.state,
            district=payload.district,
            season=payload.season,
            cultivated_area=payload.cultivated_area,
            soil_parameters=payload.soil_parameters,
            rainfall=payload.rainfall,
            temperature=payload.temperature,
            irrigation_available=payload.irrigation_available,
            historical_yield=payload.historical_yield,
        )
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    doc = {
        **payload.model_dump(),
        "user_id": current_user["_id"],
        "farm_id": farm_oid,
        **result,
        "created_at": utc_now(),
    }
    res = db.yield_predictions.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_doc(doc)


@router.post("/irrigation/recommend", status_code=status.HTTP_201_CREATED)
async def irrigation_recommend(
    payload: IrrigationRecommendRequest,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    farm_oid = _verify_optional_farm(db, payload.farm_id, current_user["_id"])

    temp = payload.temperature
    hum = payload.humidity
    rain_fc = payload.rainfall_forecast
    weather_cond = payload.weather_conditions
    weather_used = None

    if payload.use_live_weather:
        loc = payload.location or current_user.get("farm_location") or f"{current_user.get('district', '')}, {current_user.get('state', '')}"
        try:
            live = await fetch_live_weather(loc, db=db, user_id=current_user["_id"])
            if live.get("available") and live.get("current"):
                temp = live["current"]["temperature"]
                hum = live["current"]["humidity"]
                rain_fc = live["forecast_7day"][0]["rainfall_mm"] if live.get("forecast_7day") else live["current"]["rainfall_mm"]
                weather_cond = live["current"]["description"]
                weather_used = {
                    "location": live["location"],
                    "provider": live["provider"],
                    "synced_temp": temp,
                    "synced_rain_mm": rain_fc,
                    "is_cached": live.get("is_cached", False),
                }
            else:
                weather_used = {"fallback": live.get("notice") or "Used user-supplied weather inputs (live API unavailable)"}
        except Exception:
            weather_used = {"fallback": "Used user-supplied weather inputs (live API unreachable)"}

    try:
        result = predict_irrigation_schedule(
            soil_moisture=payload.soil_moisture,
            soil_type=payload.soil_type,
            crop_type=payload.crop_type,
            growth_stage=payload.growth_stage,
            temperature=temp,
            humidity=hum,
            rainfall_forecast=rain_fc,
            weather_conditions=weather_cond,
            farm_area=payload.farm_area,
        )
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    doc = {
        **payload.model_dump(),
        "temperature": temp,
        "humidity": hum,
        "rainfall_forecast": rain_fc,
        "weather_conditions": weather_cond,
        "weather_used": weather_used,
        "user_id": current_user["_id"],
        "farm_id": farm_oid,
        **result,
        "created_at": utc_now(),
    }
    res = db.irrigation_recommendations.insert_one(doc)
    doc["_id"] = res.inserted_id

    if result["irrigation_required"]:
        create_notification(
            db,
            current_user["_id"],
            category="irrigation",
            title=f"Irrigation Required — {payload.crop_type}",
            message=f"Apply {result['recommended_quantity_mm']} mm ({result['recommended_time']}).",
            severity="info",
            related_id=str(res.inserted_id),
        )

    return serialize_doc(doc)
