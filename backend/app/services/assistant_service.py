from typing import Any, Dict
import httpx
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database
from app.config import get_settings
from app.utils.mongo import utc_now

LANGUAGE_NAMES = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
}


def _build_farmer_context(db: Database, user: dict) -> str:
    uid: ObjectId = user["_id"]
    farms = list(db.farms.find({"user_id": uid}).limit(5))
    latest_soil = db.soil_analyses.find_one({"user_id": uid}, sort=[("created_at", -1)])
    latest_disease = db.disease_predictions.find_one({"user_id": uid}, sort=[("created_at", -1)])
    latest_irrigation = db.irrigation_recommendations.find_one({"user_id": uid}, sort=[("created_at", -1)])
    latest_yield = db.yield_predictions.find_one({"user_id": uid}, sort=[("created_at", -1)])

    lines = [
        f"Farmer Name: {user.get('full_name')}",
        f"Location: {user.get('village')}, {user.get('district')}, {user.get('state')} (Farm: {user.get('farm_location')})",
    ]
    if farms:
        farm_str = "; ".join(
            f"{f['farm_name']} ({f['area_hectares']} ha, Crop: {f['current_crop']}, Soil: {f['soil_type']}, Irrigation: {f['irrigation_method']})"
            for f in farms
        )
        lines.append(f"Registered Farms: {farm_str}")
    else:
        lines.append("Registered Farms: None recorded yet.")

    if latest_soil:
        lines.append(
            f"Latest Soil Report: Health={latest_soil.get('soil_health_class')} (Score {latest_soil.get('soil_health_score')}/100), "
            f"N={latest_soil.get('nitrogen')}, P={latest_soil.get('phosphorus')}, K={latest_soil.get('potassium')}, pH={latest_soil.get('ph')}"
        )
    else:
        lines.append("Latest Soil Report: No lab soil report submitted yet.")

    if latest_disease:
        lines.append(
            f"Latest Disease Scan: Crop={latest_disease.get('affected_crop')}, "
            f"Prediction={latest_disease.get('disease_name')} (Confidence {round(latest_disease.get('confidence_score', 0)*100, 1)}%)"
        )
    else:
        lines.append("Latest Disease Scan: None recorded yet.")

    if latest_irrigation:
        lines.append(
            f"Latest Irrigation Advisory: Required={latest_irrigation.get('irrigation_required')}, "
            f"Qty={latest_irrigation.get('recommended_quantity_mm')} mm"
        )

    if latest_yield:
        lines.append(
            f"Latest Yield Forecast: Crop={latest_yield.get('crop_type')}, "
            f"Expected={latest_yield.get('expected_yield_per_hectare')} t/ha"
        )

    return "\n".join(lines)


async def chat_with_assistant(db: Database, user: dict, message: str, language: str) -> Dict[str, Any]:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_API_KEY is not configured in backend environment variables.",
        )

    context_summary = _build_farmer_context(db, user)
    target_lang = LANGUAGE_NAMES.get(language, "English")

    system_prompt = (
        f"You are AgriSmart AI, a helpful agricultural advisor for Indian farmers. "
        f"Respond strictly in {target_lang}. "
        "Below is the farmer's actual verified data from MongoDB. "
        "Ground your response in this data when relevant. "
        "CRITICAL RULE: Never invent soil readings, disease diagnoses, weather values, or claim to have analyzed data that is marked as not supplied or not recorded yet.\n\n"
        f"--- FARMER VERIFIED CONTEXT ---\n{context_summary}"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 700,
                },
            )
            res.raise_for_status()
            data = res.json()
            reply = data["choices"][0]["message"]["content"].strip()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq AI service error: {exc}",
        ) from exc

    db.assistant_conversations.insert_one({
        "user_id": user["_id"],
        "language": language,
        "user_message": message,
        "assistant_reply": reply,
        "context_summary": context_summary,
        "model_used": settings.GROQ_MODEL,
        "created_at": utc_now(),
    })

    return {"reply": reply, "language": language, "model_used": settings.GROQ_MODEL}
