from datetime import datetime, timezone
from typing import Any, Dict, List
import httpx
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database
from app.config import get_settings
from app.services.notification_service import create_notification
from app.utils.mongo import utc_now

WMO_CODES = {
    0: ("Clear", "clear sky"),
    1: ("Clear", "mainly clear"),
    2: ("Clouds", "partly cloudy"),
    3: ("Clouds", "overcast"),
    45: ("Fog", "foggy"),
    48: ("Fog", "rime fog"),
    51: ("Drizzle", "light drizzle"),
    53: ("Drizzle", "moderate drizzle"),
    55: ("Drizzle", "dense drizzle"),
    61: ("Rain", "slight rain"),
    63: ("Rain", "moderate rain"),
    65: ("Rain", "heavy rain"),
    71: ("Snow", "slight snow"),
    80: ("Rain", "rain showers"),
    81: ("Rain", "moderate rain showers"),
    82: ("Storm", "violent rain showers"),
    95: ("Thunderstorm", "thunderstorm"),
}


def _build_alerts_and_advisory(current: dict, forecast: List[dict]) -> tuple[List[dict], List[str]]:
    alerts: List[dict] = []
    advisory: List[str] = []

    temp = current.get("temperature", 25)
    humidity = current.get("humidity", 50)
    wind = current.get("wind_speed", 5)
    rain_today = current.get("rainfall_mm", 0)
    rain_7d = sum(d.get("rainfall_mm", 0) for d in forecast)

    if temp >= 38:
        alerts.append({
            "type": "temperature",
            "severity": "warning",
            "message": f"Heat stress alert ({temp}°C): Schedule irrigation early morning or late evening and apply mulching.",
        })
        advisory.append("High temperature detected — avoid foliar spraying during midday hours.")
    elif temp <= 8:
        alerts.append({
            "type": "temperature",
            "severity": "warning",
            "message": f"Low temperature / frost risk ({temp}°C): Protect sensitive seedlings and nursery beds.",
        })

    if humidity >= 82:
        alerts.append({
            "type": "humidity",
            "severity": "warning",
            "message": f"High humidity ({humidity}%): Elevated risk of fungal leaf blight and powdery mildew.",
        })
        advisory.append("Inspect crop leaves closely for early fungal lesions due to high ambient humidity.")

    if rain_today >= 20 or rain_7d >= 80:
        alerts.append({
            "type": "rainfall",
            "severity": "warning",
            "message": f"Heavy rainfall expected ({round(rain_7d, 1)} mm over 7 days): Ensure field drainage and pause irrigation.",
        })
        advisory.append("Clear field drainage channels and delay fertilizer top-dressing until heavy rain passes.")
    elif rain_7d < 5:
        advisory.append("Minimal rainfall forecast in the next 7 days — monitor soil moisture closely for irrigation scheduling.")

    if wind >= 30:
        alerts.append({
            "type": "severe_weather",
            "severity": "critical",
            "message": f"High wind speed ({wind} km/h): Postpone pesticide spraying to avoid spray drift.",
        })

    if not advisory:
        advisory.append("Weather conditions are favorable for routine field inspection and scheduled crop operations.")

    return alerts, advisory


async def fetch_live_weather(location: str, db: Database | None = None, user_id: ObjectId | None = None) -> Dict[str, Any]:
    settings = get_settings()
    clean_location = location.strip() or "Guntur, India"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # 1) Try OpenWeather if WEATHER_API_KEY is configured
        if settings.WEATHER_API_KEY:
            try:
                cur_res = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={"q": clean_location, "appid": settings.WEATHER_API_KEY, "units": "metric"},
                )
                if cur_res.status_code == 200:
                    cur_json = cur_res.json()
                    lat = cur_json["coord"]["lat"]
                    lon = cur_json["coord"]["lon"]
                    fc_res = await client.get(
                        "https://api.openweathermap.org/data/2.5/forecast",
                        params={"lat": lat, "lon": lon, "appid": settings.WEATHER_API_KEY, "units": "metric"},
                    )
                    forecast_7day: List[dict] = []
                    if fc_res.status_code == 200:
                        by_day: Dict[str, List[dict]] = {}
                        for item in fc_res.json().get("list", []):
                            day_str = item["dt_txt"][:10]
                            by_day.setdefault(day_str, []).append(item)
                        for day_str, entries in list(by_day.items())[:7]:
                            temps = [e["main"]["temp"] for e in entries]
                            hums = [e["main"]["humidity"] for e in entries]
                            rains = [e.get("rain", {}).get("3h", 0.0) for e in entries]
                            winds = [e["wind"]["speed"] * 3.6 for e in entries]
                            mid = entries[len(entries) // 2]
                            forecast_7day.append({
                                "date": day_str,
                                "temp_min": round(min(temps), 1),
                                "temp_max": round(max(temps), 1),
                                "humidity": round(sum(hums) / len(hums), 1),
                                "rainfall_mm": round(sum(rains), 1),
                                "wind_speed": round(sum(winds) / len(winds), 1),
                                "condition": mid["weather"][0]["main"],
                                "description": mid["weather"][0]["description"],
                            })

                    current = {
                        "temperature": round(cur_json["main"]["temp"], 1),
                        "humidity": round(cur_json["main"]["humidity"], 1),
                        "rainfall_mm": round(cur_json.get("rain", {}).get("1h", 0.0), 1),
                        "wind_speed": round(cur_json["wind"]["speed"] * 3.6, 1),
                        "condition": cur_json["weather"][0]["main"],
                        "description": cur_json["weather"][0]["description"],
                    }
                    alerts, advisory = _build_alerts_and_advisory(current, forecast_7day)
                    payload = {
                        "location": f"{cur_json.get('name', clean_location)}, {cur_json.get('sys', {}).get('country', '')}".strip(", "),
                        "latitude": lat,
                        "longitude": lon,
                        "provider": "OpenWeatherMap API",
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                        "current": current,
                        "forecast_7day": forecast_7day,
                        "alerts": alerts,
                        "crop_advisory": advisory,
                    }
                    _persist_weather(db, user_id, payload)
                    return payload
            except httpx.HTTPError:
                pass

        # 2) Real Open-Meteo API (provides genuine 7-day daily forecast + geocoding)
        geo_query = clean_location.split(",")[0].strip()
        try:
            geo_res = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": geo_query, "count": 1, "language": "en", "format": "json"},
            )
            geo_res.raise_for_status()
            geo_data = geo_res.json()
            results = geo_data.get("results") or []
            if not results:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Could not geocode location '{clean_location}' for live weather.",
                )
            loc = results[0]
            lat, lon = loc["latitude"], loc["longitude"]
            resolved_name = ", ".join(filter(None, [loc.get("name"), loc.get("admin1"), loc.get("country")]))

            meteo_res = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,relative_humidity_2m_mean",
                    "timezone": "auto",
                    "forecast_days": 7,
                },
            )
            meteo_res.raise_for_status()
            m = meteo_res.json()
            cur = m["current"]
            cond, desc = WMO_CODES.get(cur.get("weather_code", 0), ("Clear", "clear sky"))
            current = {
                "temperature": round(cur["temperature_2m"], 1),
                "humidity": round(cur["relative_humidity_2m"], 1),
                "rainfall_mm": round(cur.get("precipitation", 0.0), 1),
                "wind_speed": round(cur.get("wind_speed_10m", 0.0), 1),
                "condition": cond,
                "description": desc,
            }

            daily = m["daily"]
            forecast_7day = []
            for idx, day_date in enumerate(daily["time"]):
                d_cond, d_desc = WMO_CODES.get(daily["weather_code"][idx], ("Clear", "clear"))
                forecast_7day.append({
                    "date": day_date,
                    "temp_min": round(daily["temperature_2m_min"][idx], 1),
                    "temp_max": round(daily["temperature_2m_max"][idx], 1),
                    "humidity": round(daily.get("relative_humidity_2m_mean", [current["humidity"]] * 7)[idx], 1),
                    "rainfall_mm": round(daily["precipitation_sum"][idx], 1),
                    "wind_speed": round(daily["wind_speed_10m_max"][idx], 1),
                    "condition": d_cond,
                    "description": d_desc,
                })

            alerts, advisory = _build_alerts_and_advisory(current, forecast_7day)
            payload = {
                "location": resolved_name,
                "latitude": lat,
                "longitude": lon,
                "provider": "Open-Meteo Weather API",
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "current": current,
                "forecast_7day": forecast_7day,
                "alerts": alerts,
                "crop_advisory": advisory,
            }
            _persist_weather(db, user_id, payload)
            return payload
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to retrieve live weather from weather provider: {exc}",
            ) from exc


def _persist_weather(db: Database | None, user_id: ObjectId | None, payload: Dict[str, Any]) -> None:
    if db is None or user_id is None:
        return
    now = utc_now()
    db.weather_records.insert_one({
        "user_id": user_id,
        "location": payload["location"],
        "latitude": payload["latitude"],
        "longitude": payload["longitude"],
        "current": payload["current"],
        "forecast_7day": payload["forecast_7day"],
        "alerts": payload["alerts"],
        "crop_advisory": payload["crop_advisory"],
        "provider": payload["provider"],
        "fetched_at": now,
        "created_at": now,
    })
    for alert in payload["alerts"]:
        if alert.get("severity") in {"warning", "critical"}:
            recent = db.notifications.find_one({
                "user_id": user_id,
                "category": "weather",
                "message": alert["message"],
            })
            if not recent:
                create_notification(
                    db,
                    user_id,
                    category="weather",
                    title=f"Weather Alert — {payload['location']}",
                    message=alert["message"],
                    severity=alert["severity"],
                )
