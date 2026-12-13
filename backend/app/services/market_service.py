import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx
from pymongo.database import Database
from app.config import get_settings
from app.utils.mongo import serialize_doc, utc_now

logger = logging.getLogger(__name__)

AGMARKNET_RESOURCE_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
AGMARKNET_TIMEOUT = httpx.Timeout(connect=5.0, read=12.0, write=5.0, pool=5.0)
MAX_ATTEMPTS = 3
BASE_BACKOFF_SECONDS = 1.0
RETRYABLE_STATUS_CODES = frozenset({502, 503, 504})


def _sanitize_error_detail(detail: str, api_key: str) -> str:
    sanitized = str(detail)
    if api_key:
        sanitized = sanitized.replace(api_key, "[REDACTED]")
    return sanitized[:300]


def _query_cached_records(
    db: Database,
    commodity: Optional[str],
    state: Optional[str],
    district: Optional[str],
    limit: int,
) -> List[Dict[str, Any]]:
    query: Dict[str, Any] = {}
    if commodity:
        query["commodity"] = {"$regex": commodity, "$options": "i"}
    if state:
        query["state"] = {"$regex": state, "$options": "i"}
    if district:
        query["district"] = {"$regex": district, "$options": "i"}
    docs = list(db.market_prices.find(query).sort("arrival_date", -1).limit(limit))
    results: List[Dict[str, Any]] = []
    for d in docs:
        item = serialize_doc(d)
        item["is_cached"] = True
        results.append(item)
    return results


async def fetch_market_prices(
    db: Database,
    commodity: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    limit: int = 50,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    settings = get_settings()
    api_key = (settings.DATA_GOV_API_KEY or "").strip()
    records: List[Dict[str, Any]] = []
    source_label = "AGMARKNET / data.gov.in"
    notice: Optional[str] = None
    api_status = "missing_api_key"
    http_status: Optional[int] = None
    is_live = False
    data_origin = "unavailable"

    if api_key:
        params: Dict[str, Any] = {
            "api-key": api_key,
            "format": "json",
            "limit": limit,
        }
        if commodity:
            params["filters[commodity]"] = commodity
        if state:
            params["filters[state]"] = state
        if district:
            params["filters[district]"] = district

        last_error_reason = ""
        async with httpx.AsyncClient(timeout=AGMARKNET_TIMEOUT) as client:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    res = await client.get(AGMARKNET_RESOURCE_URL, params=params)
                    http_status = res.status_code

                    if res.status_code == 200:
                        payload = res.json()
                        raw_records = payload.get("records") or []
                        if not isinstance(raw_records, list):
                            raw_records = []

                        if len(raw_records) == 0:
                            api_status = "empty_records"
                            logger.info(
                                "AGMARKNET API returned HTTP 200 with 0 records (commodity=%s, state=%s, district=%s).",
                                commodity,
                                state,
                                district,
                            )
                            notice = (
                                "Government AGMARKNET API responded (HTTP 200) but returned 0 mandi records "
                                "for the selected filters."
                            )
                        else:
                            for r in raw_records:
                                item = {
                                    "commodity": r.get("commodity", "Unknown"),
                                    "state": r.get("state", ""),
                                    "district": r.get("district", ""),
                                    "market": r.get("market", ""),
                                    "min_price": float(r.get("min_price") or 0),
                                    "max_price": float(r.get("max_price") or 0),
                                    "modal_price": float(r.get("modal_price") or 0),
                                    "unit": "Quintal",
                                    "arrival_date": r.get("arrival_date", ""),
                                    "source": "AGMARKNET (data.gov.in)",
                                    "fetched_at": utc_now(),
                                }
                                db.market_prices.update_one(
                                    {
                                        "commodity": item["commodity"],
                                        "state": item["state"],
                                        "district": item["district"],
                                        "market": item["market"],
                                        "arrival_date": item["arrival_date"],
                                    },
                                    {"$set": item},
                                    upsert=True,
                                )
                                records.append({**item, "fetched_at": item["fetched_at"].isoformat(), "is_cached": False})

                            api_status = "ok"
                            is_live = True
                            data_origin = "live"
                            logger.info(
                                "AGMARKNET API returned HTTP 200 with %d live mandi records (refresh=%s).",
                                len(records),
                                force_refresh,
                            )
                        break

                    error_snippet = _sanitize_error_detail(res.text or res.reason_phrase or "HTTP error", api_key)
                    logger.warning(
                        "AGMARKNET API attempt %d/%d returned HTTP %d: %s",
                        attempt,
                        MAX_ATTEMPTS,
                        res.status_code,
                        error_snippet,
                    )

                    if res.status_code in RETRYABLE_STATUS_CODES:
                        api_status = "upstream_unavailable"
                        last_error_reason = (
                            f"HTTP {res.status_code} ({res.reason_phrase or 'Gateway Error'})"
                        )
                        if attempt < MAX_ATTEMPTS:
                            await asyncio.sleep(BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                            continue
                    else:
                        api_status = "http_error"
                        last_error_reason = f"HTTP {res.status_code}"
                    break

                except httpx.TimeoutException as exc:
                    http_status = None
                    api_status = "timeout"
                    err_name = type(exc).__name__
                    sanitized = _sanitize_error_detail(str(exc) or err_name, api_key)
                    last_error_reason = f"Connection or read timeout ({err_name})"
                    logger.warning(
                        "AGMARKNET API attempt %d/%d timed out (%s): %s",
                        attempt,
                        MAX_ATTEMPTS,
                        err_name,
                        sanitized,
                    )
                    if attempt < MAX_ATTEMPTS:
                        await asyncio.sleep(BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                        continue
                    break

                except httpx.HTTPError as exc:
                    http_status = None
                    api_status = "upstream_unavailable"
                    err_name = type(exc).__name__
                    sanitized = _sanitize_error_detail(str(exc) or err_name, api_key)
                    last_error_reason = f"Network error ({err_name}): {sanitized}"
                    logger.error(
                        "AGMARKNET API attempt %d/%d failed with transport error (%s): %s",
                        attempt,
                        MAX_ATTEMPTS,
                        err_name,
                        sanitized,
                    )
                    if attempt < MAX_ATTEMPTS:
                        await asyncio.sleep(BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                        continue
                    break

        if not is_live and api_status != "empty_records":
            notice = (
                f"Government AGMARKNET API (api.data.gov.in) is currently unavailable "
                f"({last_error_reason or 'upstream failure'} after {MAX_ATTEMPTS} attempt(s))."
            )
    else:
        logger.info("AGMARKNET live fetch skipped: DATA_GOV_API_KEY is not configured.")
        notice = (
            "DATA_GOV_API_KEY is not configured. Add a Government of India (data.gov.in) API key "
            "in backend .env to fetch live AGMARKNET mandi prices."
        )

    # Fallback to previously fetched verified MongoDB records when live API returned no records
    if not records:
        cached = _query_cached_records(db, commodity, state, district, limit)
        if cached:
            records = cached
            data_origin = "cached_mongodb"
            source_label = "Verified MongoDB Cache (Historical AGMARKNET)"
            dates = sorted({r.get("arrival_date", "") for r in cached if r.get("arrival_date")}, reverse=True)
            date_summary = f" (arrival dates: {', '.join(dates[:3])})" if dates else ""
            cache_msg = (
                f" Showing {len(cached)} verified cached MongoDB record(s) from {source_label}{date_summary}."
            )
            notice = f"{notice}{cache_msg}" if notice else cache_msg.strip()
        else:
            data_origin = "unavailable"
            unavailable_msg = "Government market data is temporarily unavailable. No verified cached prices are available."
            if api_status == "empty_records":
                notice = f"{notice} {unavailable_msg}" if notice else unavailable_msg
            elif api_status == "missing_api_key":
                notice = f"{notice} {unavailable_msg}" if notice else unavailable_msg
            else:
                notice = unavailable_msg if not notice else f"{unavailable_msg} ({last_error_reason or api_status})"

    best_market = None
    if records:
        top = max(records, key=lambda x: x.get("modal_price", 0))
        origin_tag = "cached historical record" if top.get("is_cached") else "live mandi record"
        best_market = {
            "market": top["market"],
            "district": top["district"],
            "state": top["state"],
            "commodity": top["commodity"],
            "modal_price": top["modal_price"],
            "reason": (
                f"Highest modal price (₹{top['modal_price']}/Quintal) from {origin_tag} "
                f"dated {top['arrival_date'] or 'N/A'}."
            ),
        }

    trends = [
        {"date": r["arrival_date"], "commodity": r["commodity"], "modal_price": r["modal_price"]}
        for r in records[:15]
    ]

    return {
        "records": records,
        "source": source_label,
        "data_origin": data_origin,
        "api_status": api_status,
        "http_status": http_status,
        "is_live": is_live,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "best_market_suggestion": best_market,
        "price_trends": trends,
        "notice": notice,
    }
