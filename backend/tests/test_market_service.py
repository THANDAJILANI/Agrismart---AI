import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import httpx
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.security.auth import get_current_user
from app.services import market_service


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key, direction):
        reverse = direction == -1
        self._docs.sort(key=lambda d: d.get(key, ""), reverse=reverse)
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


class _FakeCollection:
    def __init__(self, initial=None):
        self.docs = list(initial or [])

    def update_one(self, flt, update, upsert=False):
        set_doc = update.get("$set", {})
        for idx, d in enumerate(self.docs):
            if all(d.get(k) == v for k, v in flt.items()):
                self.docs[idx] = {**d, **set_doc}
                return
        if upsert:
            self.docs.append({"_id": f"id_{len(self.docs) + 1}", **set_doc})

    def find(self, query):
        matched = []
        for d in self.docs:
            ok = True
            for k, cond in query.items():
                if isinstance(cond, dict) and "$regex" in cond:
                    if cond["$regex"].lower() not in str(d.get(k, "")).lower():
                        ok = False
                        break
                elif d.get(k) != cond:
                    ok = False
                    break
            if ok:
                matched.append(d)
        return _FakeCursor(matched)


class _FakeDB:
    def __init__(self, cached_prices=None):
        self.market_prices = _FakeCollection(cached_prices)


def _mock_settings(api_key: str):
    return SimpleNamespace(DATA_GOV_API_KEY=api_key)


def test_market_prices_http_200_valid_records(monkeypatch):
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings("secret-gov-key"))
    db = _FakeDB()

    mock_response = httpx.Response(
        200,
        json={
            "records": [
                {
                    "commodity": "Paddy(Dhan)(Common)",
                    "state": "Andhra Pradesh",
                    "district": "Guntur",
                    "market": "Tenali",
                    "min_price": "2150",
                    "max_price": "2300",
                    "modal_price": "2240",
                    "arrival_date": "12/12/2026",
                }
            ]
        },
        request=httpx.Request("GET", market_service.AGMARKNET_RESOURCE_URL),
    )

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)
    monkeypatch.setattr(market_service.httpx, "AsyncClient", lambda timeout: mock_client)

    res = asyncio.run(market_service.fetch_market_prices(db, commodity="Paddy", state="Andhra Pradesh"))
    assert res["is_live"] is True
    assert res["data_origin"] == "live"
    assert res["api_status"] == "ok"
    assert res["http_status"] == 200
    assert len(res["records"]) == 1
    assert res["records"][0]["is_cached"] is False
    assert res["records"][0]["arrival_date"] == "12/12/2026"
    assert len(db.market_prices.docs) == 1


def test_market_prices_http_502_retries_exponential_backoff_and_cached_fallback(monkeypatch, caplog):
    secret = "super-secret-data-gov-key-999"
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings(secret))

    cached = [
        {
            "_id": "cached1",
            "commodity": "Rice",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "market": "Tenali APMC",
            "min_price": 2100.0,
            "max_price": 2250.0,
            "modal_price": 2200.0,
            "unit": "Quintal",
            "arrival_date": "01/12/2026",
            "source": "AGMARKNET (data.gov.in)",
        }
    ]
    db = _FakeDB(cached_prices=cached)

    bad_gateway = httpx.Response(
        502,
        text=f"<html>Bad Gateway for api-key={secret}</html>",
        request=httpx.Request("GET", market_service.AGMARKNET_RESOURCE_URL),
    )

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=bad_gateway)
    monkeypatch.setattr(market_service.httpx, "AsyncClient", lambda timeout: mock_client)

    sleep_calls = []

    async def fake_sleep(delay):
        sleep_calls.append(delay)

    monkeypatch.setattr(market_service.asyncio, "sleep", fake_sleep)

    with caplog.at_level(logging.WARNING):
        res = asyncio.run(market_service.fetch_market_prices(db, state="Andhra Pradesh"))

    # Limited retries with exponential backoff (3 attempts -> sleeps 1s, 2s)
    assert mock_client.get.await_count == 3
    assert sleep_calls == [1.0, 2.0]

    # HTTP 502 logged without leaking API key
    assert "502" in caplog.text
    assert secret not in caplog.text

    # Verified cached MongoDB fallback with original arrival date and not labeled as live
    assert res["is_live"] is False
    assert res["data_origin"] == "cached_mongodb"
    assert res["api_status"] == "upstream_unavailable"
    assert res["http_status"] == 502
    assert len(res["records"]) == 1
    assert res["records"][0]["is_cached"] is True
    assert res["records"][0]["arrival_date"] == "01/12/2026"
    assert "unavailable" in res["notice"].lower()
    assert "502" in res["notice"]


def test_market_prices_timeout_with_no_cache(monkeypatch, caplog):
    secret = "timeout-secret-key"
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings(secret))
    db = _FakeDB()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(
        side_effect=httpx.ReadTimeout(f"Timed out calling ?api-key={secret}")
    )
    monkeypatch.setattr(market_service.httpx, "AsyncClient", lambda timeout: mock_client)

    sleep_calls = []
    monkeypatch.setattr(market_service.asyncio, "sleep", AsyncMock(side_effect=lambda d: sleep_calls.append(d)))

    with caplog.at_level(logging.WARNING):
        res = asyncio.run(market_service.fetch_market_prices(db))

    assert mock_client.get.await_count == 3
    assert sleep_calls == [1.0, 2.0]
    assert secret not in caplog.text
    assert res["is_live"] is False
    assert res["api_status"] == "timeout"
    assert res["data_origin"] == "unavailable"
    assert res["records"] == []
    assert "unavailable" in res["notice"].lower()


def test_market_prices_missing_api_key(monkeypatch):
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings(""))
    cached = [
        {
            "_id": "cached2",
            "commodity": "Cotton",
            "state": "Telangana",
            "district": "Warangal",
            "market": "Warangal",
            "min_price": 6800.0,
            "max_price": 7100.0,
            "modal_price": 6950.0,
            "unit": "Quintal",
            "arrival_date": "28/11/2026",
            "source": "AGMARKNET (data.gov.in)",
        }
    ]
    db = _FakeDB(cached_prices=cached)

    # Ensure no HTTP client is constructed when API key is missing
    def fail_client(*args, **kwargs):
        raise AssertionError("HTTP client must not be called when DATA_GOV_API_KEY is missing")

    monkeypatch.setattr(market_service.httpx, "AsyncClient", fail_client)

    res = asyncio.run(market_service.fetch_market_prices(db))
    assert res["is_live"] is False
    assert res["api_status"] == "missing_api_key"
    assert res["data_origin"] == "cached_mongodb"
    assert len(res["records"]) == 1
    assert res["records"][0]["is_cached"] is True
    assert res["records"][0]["arrival_date"] == "28/11/2026"
    assert "DATA_GOV_API_KEY" in res["notice"]


def test_market_prices_http_200_empty_records(monkeypatch):
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings("valid-key"))
    db = _FakeDB()

    empty_resp = httpx.Response(
        200,
        json={"records": []},
        request=httpx.Request("GET", market_service.AGMARKNET_RESOURCE_URL),
    )
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=empty_resp)
    monkeypatch.setattr(market_service.httpx, "AsyncClient", lambda timeout: mock_client)

    res = asyncio.run(market_service.fetch_market_prices(db, commodity="Saffron"))
    assert mock_client.get.await_count == 1
    assert res["is_live"] is False
    assert res["api_status"] == "empty_records"
    assert res["http_status"] == 200
    assert res["data_origin"] == "unavailable"
    assert res["records"] == []
    assert "0 mandi records" in res["notice"]


def test_manual_refresh_endpoint(monkeypatch):
    monkeypatch.setattr(market_service, "get_settings", lambda: _mock_settings("valid-key"))
    db = _FakeDB()

    mock_response = httpx.Response(
        200,
        json={"records": []},
        request=httpx.Request("GET", market_service.AGMARKNET_RESOURCE_URL),
    )
    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)
    monkeypatch.setattr(market_service.httpx, "AsyncClient", lambda timeout: mock_client)

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: {"_id": "u1", "role": "farmer"}
    try:
        client = TestClient(app)
        res = client.post("/api/market-prices/refresh?commodity=Rice")
        assert res.status_code == 200
        assert res.json()["api_status"] == "empty_records"
    finally:
        app.dependency_overrides.clear()
