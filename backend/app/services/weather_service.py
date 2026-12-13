import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx
from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import PyMongoError
from app.config import get_settings
from app.services.notification_service import create_notification
from app.utils.mongo import utc_now

logger = logging.getLogger(__name__)

WEATHER_CACHE_TTL_SECONDS = 45 * 60  # 45 minutes (within 30-60 min requirement)
WEATHER_TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)
MAX_ATTEMPTS = 3
BASE_BACKOFF_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 10.0
RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})

# In-memory cache: location_key -> (expires_at_monotonic, payload)
_WEATHER_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_INFLIGHT_LOCKS: Dict[str, asyncio.Lock] = {}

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


def _normalize_location_key(location: str) -> str:
    return " ".join(location.strip().lower().split())


def _get_location_lock(loc_key: str) -> asyncio.Lock:
    lock = _INFLIGHT_LOCKS.get(loc_key)
    if lock is None:
        lock = asyncio.Lock()
        _INFLIGHT_LOCKS[loc_key] = lock
    return lock


def _parse_retry_after(header_value: Optional[str]) -> Optional[float]:
    if not header_value:
        return None
    try:
        seconds = float(header_value.strip())
        return max(0.0, seconds)
    except ValueError:
        return None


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


def _get_cached_weather_from_memory(loc_key: str, allow_stale: bool = False) -> Optional[Dict[str, Any]]:
    entry = _WEATHER_CACHE.get(loc_key)
    if not entry:
        return None
    expires_at, payload = entry
    now_mono = time.monotonic()
    if now_mono <= expires_at:
        return {**payload, "is_cached": True, "is_stale": False}
    if allow_stale:
        return {**payload, "is_cached": True, "is_stale": True}
    return None


def _get_cached_weather_from_db(
    db: Optional[Database],
    loc_key: str,
    clean_location: str,
    allow_stale: bool = False,
) -> Optional[Dict[str, Any]]:
    if db is None:
        return None
    try:
        city_token = clean_location.split(",")[0].strip()
        query: Dict[str, Any] = {
            "$or": [
                {"location_key": loc_key},
                {"location": {"$regex": f"^{city_token}", "$options": "i"}} if city_token else {"location": clean_location},
            ]
        }
        if not allow_stale:
            cutoff = utc_now() - timedelta(seconds=WEATHER_CACHE_TTL_SECONDS)
            query["fetched_at"] = {"$gte": cutoff}

        doc = db.weather_records.find_one(query, sort=[("fetched_at", -1)])
        if not doc or not doc.get("current"):
            return None

        fetched_at = doc.get("fetched_at")
        fetched_iso = fetched_at.isoformat() if isinstance(fetched_at, datetime) else str(fetched_at or "")
        is_stale = True
        if isinstance(fetched_at, datetime):
            ft = fetched_at if fetched_at.tzinfo else fetched_at.replace(tzinfo=timezone.utc)
            is_stale = (utc_now() - ft).total_seconds() > WEATHER_CACHE_TTL_SECONDS

        return {
            "available": True,
            "location": doc.get("location", clean_location),
            "latitude": doc.get("latitude"),
            "longitude": doc.get("longitude"),
            "provider": f"{doc.get('provider', 'Weather API')} (Cached)",
            "fetched_at": fetched_iso,
            "current": doc["current"],
            "forecast_7day": doc.get("forecast_7day", []),
            "alerts": doc.get("alerts", []),
            "crop_advisory": doc.get("crop_advisory", []),
            "is_cached": True,
            "is_stale": is_stale,
        }
    except PyMongoError as exc:
        logger.warning("Failed reading weather cache from MongoDB: %s", exc)
        return None


async def _request_with_backoff(
    client: httpx.AsyncClient,
    url: str,
    params: Dict[str, Any],
    provider_label: str,
) -> Optional[httpx.Response]:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            res = await client.get(url, params=params)
            if res.status_code == 200:
                return res

            logger.warning(
                "%s request attempt %d/%d returned HTTP %d",
                provider_label,
                attempt,
                MAX_ATTEMPTS,
                res.status_code,
            )

            if res.status_code in RETRYABLE_STATUS_CODES:
                retry_after = _parse_retry_after(res.headers.get("Retry-After"))
                if retry_after is not None and retry_after > MAX_RETRY_AFTER_SECONDS:
                    logger.warning(
                        "%s Retry-After (%.1fs) exceeds cap (%.1fs); aborting retries to use cache fallback.",
                        provider_label,
                        retry_after,
                        MAX_RETRY_AFTER_SECONDS,
                    )
                    return None
                if attempt < MAX_ATTEMPTS:
                    delay = retry_after if retry_after is not None else BASE_BACKOFF_SECONDS * (2 ** (attempt - 1))
                    await asyncio.sleep(min(delay, MAX_RETRY_AFTER_SECONDS))
                    continue
            return None

        except httpx.TimeoutException as exc:
            logger.warning(
                "%s request attempt %d/%d timed out (%s)",
                provider_label,
                attempt,
                MAX_ATTEMPTS,
                type(exc).__name__,
            )
            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                continue
            return None

        except httpx.HTTPError as exc:
            logger.warning(
                "%s request attempt %d/%d failed (%s)",
                provider_label,
                attempt,
                MAX_ATTEMPTS,
                type(exc).__name__,
            )
            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                continue
            return None

    return None


async def _fetch_openweather(client: httpx.AsyncClient, clean_location: str, api_key: str) -> Optional[Dict[str, Any]]:
    cur_res = await _request_with_backoff(
        client,
        "https://api.openweathermap.org/data/2.5/weather",
        {"q": clean_location, "appid": api_key, "units": "metric"},
        "OpenWeatherMap",
    )
    if cur_res is None:
        return None

    cur_json = cur_res.json()
    lat = cur_json["coord"]["lat"]
    lon = cur_json["coord"]["lon"]
    fc_res = await _request_with_backoff(
        client,
        "https://api.openweathermap.org/data/2.5/forecast",
        {"lat": lat, "lon": lon, "appid": api_key, "units": "metric"},
        "OpenWeatherMap Forecast",
    )
    forecast_7day: List[dict] = []
    if fc_res is not None:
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
    return {
        "available": True,
        "location": f"{cur_json.get('name', clean_location)}, {cur_json.get('sys', {}).get('country', '')}".strip(", "),
        "latitude": lat,
        "longitude": lon,
        "provider": "OpenWeatherMap API",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "current": current,
        "forecast_7day": forecast_7day,
        "alerts": alerts,
        "crop_advisory": advisory,
        "is_cached": False,
        "is_stale": False,
        "notice": None,
    }


async def _fetch_open_meteo(client: httpx.AsyncClient, clean_location: str) -> Optional[Dict[str, Any]]:
    geo_query = clean_location.split(",")[0].strip() or clean_location
    geo_res = await _request_with_backoff(
        client,
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": geo_query, "count": 1, "language": "en", "format": "json"},
        "Open-Meteo Geocoding",
    )
    if geo_res is None:
        return None

    results = geo_res.json().get("results") or []
    if not results:
        return None

    loc = results[0]
    lat, lon = loc["latitude"], loc["longitude"]
    resolved_name = ", ".join(filter(None, [loc.get("name"), loc.get("admin1"), loc.get("country")]))

    meteo_res = await _request_with_backoff(
        client,
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,relative_humidity_2m_mean",
            "timezone": "auto",
            "forecast_days": 7,
        },
        "Open-Meteo Forecast",
    )
    if meteo_res is None:
        return None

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
    return {
        "available": True,
        "location": resolved_name,
        "latitude": lat,
        "longitude": lon,
        "provider": "Open-Meteo Weather API",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "current": current,
        "forecast_7day": forecast_7day,
        "alerts": alerts,
        "crop_advisory": advisory,
        "is_cached": False,
        "is_stale": False,
        "notice": None,
    }


async def fetch_live_weather(
    location: str,
    db: Database | None = None,
    user_id: ObjectId | None = None,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    settings = get_settings()
    clean_location = location.strip() or "Guntur, India"
    loc_key = _normalize_location_key(clean_location)

    # 1. Check fresh cache before acquiring lock (fast path)
    if not force_refresh:
        mem_hit = _get_cached_weather_from_memory(loc_key, allow_stale=False)
        if mem_hit is not None:
            return mem_hit
        db_hit = _get_cached_weather_from_db(db, loc_key, clean_location, allow_stale=False)
        if db_hit is not None:
            _WEATHER_CACHE[loc_key] = (time.monotonic() + WEATHER_CACHE_TTL_SECONDS, db_hit)
            return db_hit

    # 2. Single-flight lock prevents duplicate simultaneous upstream requests for the same location
    lock = _get_location_lock(loc_key)
    async with lock:
        if not force_refresh:
            mem_hit = _get_cached_weather_from_memory(loc_key, allow_stale=False)
            if mem_hit is not None:
                return mem_hit
            db_hit = _get_cached_weather_from_db(db, loc_key, clean_location, allow_stale=False)
            if db_hit is not None:
                _WEATHER_CACHE[loc_key] = (time.monotonic() + WEATHER_CACHE_TTL_SECONDS, db_hit)
                return db_hit

        payload: Optional[Dict[str, Any]] = None
        async with httpx.AsyncClient(timeout=WEATHER_TIMEOUT) as client:
            if settings.WEATHER_API_KEY:
                payload = await _fetch_openweather(client, clean_location, settings.WEATHER_API_KEY)
            if payload is None:
                payload = await _fetch_open_meteo(client, clean_location)

        if payload is not None:
            _WEATHER_CACHE[loc_key] = (time.monotonic() + WEATHER_CACHE_TTL_SECONDS, payload)
            _persist_weather(db, user_id, payload, loc_key)
            return payload

        # 3. Upstream failed (e.g. HTTP 429 / timeout): return previously cached weather with timestamp
        stale = _get_cached_weather_from_memory(loc_key, allow_stale=True) or _get_cached_weather_from_db(
            db, loc_key, clean_location, allow_stale=True
        )
        if stale is not None:
            stale["notice"] = (
                f"Live weather service is temporarily rate-limited or unavailable. "
                f"Showing previously cached weather recorded at {stale['fetched_at']}."
            )
            return stale

        # 4. No cache exists: return friendly unavailable response without fabricating weather
        return {
            "available": False,
            "location": clean_location,
            "latitude": None,
            "longitude": None,
            "provider": "Weather Service Unavailable",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "current": None,
            "forecast_7day": [],
            "alerts": [],
            "crop_advisory": [],
            "is_cached": False,
            "is_stale": False,
            "notice": "Weather data is temporarily unavailable due to provider rate limits or connectivity. Please try again in a few minutes.",
        }


def _persist_weather(db: Database | None, user_id: ObjectId | None, payload: Dict[str, Any], loc_key: str) -> None:
    if db is None or user_id is None:
        return
    try:
        now = utc_now()
        db.weather_records.insert_one({
            "user_id": user_id,
            "location_key": loc_key,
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
    except PyMongoError as exc:
        logger.warning("Failed persisting weather record to MongoDB: %s", exc)
