from collections import defaultdict
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.database import get_db
from app.schemas.schemas import AssistantChatRequest
from app.security.auth import require_roles
from app.services.assistant_service import chat_with_assistant
from app.services.market_service import fetch_market_prices
from app.services.weather_service import fetch_live_weather
from app.utils.mongo import parse_object_id, serialize_doc

router = APIRouter(prefix="/api", tags=["Services"])


@router.get("/weather")
async def get_weather(
    location: Optional[str] = None,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    loc = location or current_user.get("farm_location") or f"{current_user.get('district', '')}, {current_user.get('state', '')}"
    return await fetch_live_weather(loc, db=db, user_id=current_user["_id"])


@router.get("/market-prices")
async def get_market_prices(
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    refresh: bool = Query(False),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    return await fetch_market_prices(
        db,
        commodity=commodity,
        state=state,
        district=district,
        limit=limit,
        force_refresh=refresh,
    )


@router.post("/market-prices/refresh")
async def refresh_market_prices(
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    return await fetch_market_prices(
        db,
        commodity=commodity,
        state=state,
        district=district,
        limit=limit,
        force_refresh=True,
    )


@router.get("/analytics")
def get_analytics(
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    uid = current_user["_id"]
    farms = list(db.farms.find({"user_id": uid}).sort("created_at", -1))
    soils = list(db.soil_analyses.find({"user_id": uid}).sort("created_at", 1))
    diseases = list(db.disease_predictions.find({"user_id": uid}).sort("created_at", -1))
    crops = list(db.crop_recommendations.find({"user_id": uid}).sort("created_at", -1))
    yields = list(db.yield_predictions.find({"user_id": uid}).sort("created_at", 1))
    irrigations = list(db.irrigation_recommendations.find({"user_id": uid}).sort("created_at", 1))
    activities = list(db.farm_activities.find({"user_id": uid}).sort("activity_date", -1))
    latest_market = db.market_prices.find_one({}, sort=[("arrival_date", -1)])

    latest_soil = soils[-1] if soils else None
    latest_crop_rec = crops[0] if crops else None
    latest_yield = yields[-1] if yields else None
    latest_irr = irrigations[-1] if irrigations else None

    best_crop = "Run advisor"
    if latest_crop_rec and latest_crop_rec.get("recommendations"):
        best_crop = latest_crop_rec["recommendations"][0]["crop_name"].title()

    irr_summary = "No schedule"
    if latest_irr:
        irr_summary = (
            f"{latest_irr['recommended_quantity_mm']} mm needed"
            if latest_irr.get("irrigation_required")
            else "No irrigation needed"
        )

    disease_alerts_count = sum(
        1 for d in diseases if not d.get("is_uncertain") and "healthy" not in d.get("disease_name", "").lower()
    )

    # Crop performance aggregation
    crop_perf_map: dict = defaultdict(lambda: {"yields": [], "area": 0.0})
    for y in yields:
        crop_perf_map[y["crop_type"]]["yields"].append(y["expected_yield_per_hectare"])
        crop_perf_map[y["crop_type"]]["area"] += y.get("cultivated_area", 0)
    crop_performance = [
        {
            "crop": crop,
            "expected_yield": round(sum(vals["yields"]) / len(vals["yields"]), 2),
            "area": round(vals["area"], 2),
        }
        for crop, vals in crop_perf_map.items()
    ]

    soil_health_trends = [
        {
            "date": s["created_at"].strftime("%Y-%m-%d") if hasattr(s["created_at"], "strftime") else str(s["created_at"])[:10],
            "score": s["soil_health_score"],
            "ph": s["ph"],
            "nitrogen": s["nitrogen"],
        }
        for s in soils[-15:]
    ]

    yield_history = [
        {
            "date": y["created_at"].strftime("%Y-%m-%d") if hasattr(y["created_at"], "strftime") else str(y["created_at"])[:10],
            "crop": y["crop_type"],
            "yield_per_ha": y["expected_yield_per_hectare"],
            "total_production": y["total_expected_production"],
        }
        for y in yields[-15:]
    ]

    disease_counts: dict = defaultdict(int)
    for d in diseases:
        label = "Uncertain" if d.get("is_uncertain") else d.get("disease_name", "Unknown")
        disease_counts[label] += 1
    disease_statistics = [{"disease": k, "count": v} for k, v in disease_counts.items()]

    irrigation_usage = [
        {
            "date": ir["created_at"].strftime("%Y-%m-%d") if hasattr(ir["created_at"], "strftime") else str(ir["created_at"])[:10],
            "quantity_mm": ir["recommended_quantity_mm"],
            "liters": ir["estimated_water_liters"],
        }
        for ir in irrigations[-15:]
    ]

    monthly_map: dict = defaultdict(lambda: {"expenses": 0.0, "activities": 0})
    for act in activities:
        month_key = str(act.get("activity_date", ""))[:7] or "Unknown"
        monthly_map[month_key]["expenses"] += float(act.get("expense_amount", 0.0))
        monthly_map[month_key]["activities"] += 1
    monthly_expenses = [
        {"month": m, "expenses": round(v["expenses"], 2), "activities": v["activities"]}
        for m, v in sorted(monthly_map.items())
    ]

    return {
        "summary": {
            "total_farms": len(farms),
            "current_crop": farms[0]["current_crop"] if farms else "Not set",
            "soil_health_score": latest_soil["soil_health_score"] if latest_soil else None,
            "best_crop_recommendation": best_crop,
            "expected_crop_yield": latest_yield["expected_yield_per_hectare"] if latest_yield else None,
            "irrigation_recommendation": irr_summary,
            "disease_alerts_count": disease_alerts_count,
            "latest_market_price": serialize_doc(latest_market) if latest_market else None,
        },
        "crop_performance": crop_performance,
        "soil_health_trends": soil_health_trends,
        "yield_prediction_history": yield_history,
        "disease_statistics": disease_statistics,
        "irrigation_usage": irrigation_usage,
        "monthly_expenses": monthly_expenses,
        "rainfall_analysis": [],
        "recent_activities": [serialize_doc(a) for a in activities[:10]],
    }


@router.get("/notifications")
def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    query = {"user_id": current_user["_id"]}
    total = db.notifications.count_documents(query)
    docs = list(db.notifications.find(query).sort("created_at", -1).skip(skip).limit(limit))
    return {"items": [serialize_doc(d) for d in docs], "total": total}


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    oid = parse_object_id(notification_id, "notification_id")
    updated = db.notifications.find_one_and_update(
        {"_id": oid, "user_id": current_user["_id"]},
        {"$set": {"is_read": True}},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return serialize_doc(updated)


@router.post("/assistant/chat")
async def assistant_chat(
    payload: AssistantChatRequest,
    current_user: dict = Depends(require_roles(["farmer", "admin"])),
    db: Database = Depends(get_db),
):
    return await chat_with_assistant(db, current_user, payload.message, payload.language)
