import asyncio
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import httpx

from app.services import weather_service
from app.utils.mongo import utc_now


def _clear_weather_state():
    weather_service._WEATHER_CACHE.clear()
    weather_service._INFLIGHT_LOCKS.clear()


def test_weather_cache_hit_prevents_duplicate_api_calls(monkeypatch):
    _clear_weather_state()
    monkeypatch.setattr(weather_service, "get_settings", lambda: SimpleNamespace(WEATHER_API_KEY=""))

    geo_resp = httpx.Response(
        200,
        json={"results": [{"name": "Tenali", "admin1": "Andhra Pradesh", "country": "India", "latitude": 16.24, "longitude": 80.64}]},
        request=httpx.Request("GET", "https://geocoding-api.open-meteo.com/v1/search"),
    )
    forecast_resp = httpx.Response(
        200,
        json={
            "current": {"temperature_2m": 30.2, "relative_humidity_2m": 64, "precipitation": 0.0, "weather_code": 1, "wind_speed_10m": 8.5},
            "daily": {
                "time": ["2026-12-13", "2026-12-14"],
                "weather_code": [1, 2],
                "temperature_2m_max": [32.0, 31.5],
                "temperature_2m_min": [21.0, 20.5],
                "precipitation_sum": [0.0, 1.2],
                "wind_speed_10m_max": [12.0, 10.0],
                "relative_humidity_2m_mean": [62.0, 65.0],
            },
        },
        request=httpx.Request("GET", "https://api.open-meteo.com/v1/forecast"),
    )

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=[geo_resp, forecast_resp])
    monkeypatch.setattr(weather_service.httpx, "AsyncClient", lambda timeout: mock_client)

    # Launch two simultaneous requests for the same location
    async def run_concurrent():
        return await asyncio.gather(
            weather_service.fetch_live_weather("Tenali, India"),
            weather_service.fetch_live_weather("Tenali, India"),
        )

    r1, r2 = asyncio.run(run_concurrent())
    assert r1["available"] is True
    assert r2["available"] is True
    assert r1["current"]["temperature"] == 30.2
    assert r2["is_cached"] is True
    # Only ONE geocoding + ONE forecast call total across both concurrent requests
    assert mock_client.get.await_count == 2


def test_weather_429_respects_retry_after_and_returns_stale_cache(monkeypatch):
    _clear_weather_state()
    monkeypatch.setattr(weather_service, "get_settings", lambda: SimpleNamespace(WEATHER_API_KEY=""))

    # Seed stale cache entry
    loc_key = weather_service._normalize_location_key("Guntur, India")
    cached_payload = {
        "available": True,
        "location": "Guntur, Andhra Pradesh, India",
        "latitude": 16.3,
        "longitude": 80.4,
        "provider": "Open-Meteo Weather API",
        "fetched_at": (utc_now() - timedelta(hours=2)).isoformat(),
        "current": {"temperature": 29.0, "humidity": 68, "rainfall_mm": 0.0, "wind_speed": 7.0, "condition": "Clear", "description": "clear sky"},
        "forecast_7day": [],
        "alerts": [],
        "crop_advisory": [],
    }
    weather_service._WEATHER_CACHE[loc_key] = (0.0, cached_payload)  # expired

    rate_limited = httpx.Response(
        429,
        headers={"Retry-After": "1"},
        request=httpx.Request("GET", "https://geocoding-api.open-meteo.com/v1/search"),
    )
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=rate_limited)
    monkeypatch.setattr(weather_service.httpx, "AsyncClient", lambda timeout: mock_client)

    sleep_calls = []
    monkeypatch.setattr(weather_service.asyncio, "sleep", AsyncMock(side_effect=lambda d: sleep_calls.append(d)))

    res = asyncio.run(weather_service.fetch_live_weather("Guntur, India"))
    assert mock_client.get.await_count == 3
    assert sleep_calls == [1.0, 1.0]
    assert res["available"] is True
    assert res["is_cached"] is True
    assert res["is_stale"] is True
    assert res["current"]["temperature"] == 29.0
    assert "cached weather" in res["notice"].lower()


def test_weather_429_with_no_cache_returns_friendly_unavailable(monkeypatch):
    _clear_weather_state()
    monkeypatch.setattr(weather_service, "get_settings", lambda: SimpleNamespace(WEATHER_API_KEY=""))

    rate_limited = httpx.Response(
        429,
        headers={"Retry-After": "60"},  # exceeds cap -> aborts retries immediately
        request=httpx.Request("GET", "https://geocoding-api.open-meteo.com/v1/search"),
    )
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=rate_limited)
    monkeypatch.setattr(weather_service.httpx, "AsyncClient", lambda timeout: mock_client)

    res = asyncio.run(weather_service.fetch_live_weather("Vijayawada, India"))
    assert mock_client.get.await_count == 1
    assert res["available"] is False
    assert res["current"] is None
    assert "unavailable" in res["notice"].lower()
