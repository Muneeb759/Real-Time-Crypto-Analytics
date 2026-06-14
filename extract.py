"""
Extract layer — multi-source crypto data ingestion from free APIs.

Sources:
1. CoinGecko /coins/markets       — top N coins (price, volume, market cap)
2. CoinGecko /global              — total market cap, BTC/ETH dominance
3. CoinGecko /search/trending     — trending coins
4. Alternative.me Fear & Greed    — market sentiment index
"""
import json
import os
import time
from datetime import datetime
import requests
from config import COINGECKO_URL, TOP_N
from logger import get_logger

log = get_logger(__name__)

RAW_DIR = "raw"
os.makedirs(RAW_DIR, exist_ok=True)

COINGECKO_GLOBAL = "https://api.coingecko.com/api/v3/global"
COINGECKO_TRENDING = "https://api.coingecko.com/api/v3/search/trending"
FEAR_GREED_URL = "https://api.alternative.me/fng/?limit=1"

_HEADERS = {"Accept": "application/json", "User-Agent": "crypto-analytics/1.0"}


def _get_json(url: str, params: dict | None = None,
              retries: int = 3, backoff: float = 2.0) -> dict | list:
    last = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=15, headers=_HEADERS)
            if r.status_code == 429:
                wait = backoff ** attempt
                log.warning(f"429 from {url}; sleeping {wait}s")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last = e
            log.warning(f"GET {url} attempt {attempt} failed: {e}")
            time.sleep(backoff ** attempt)
    raise RuntimeError(f"All attempts failed for {url}: {last}")


def _dump(label: str, data) -> None:
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    path = os.path.join(RAW_DIR, f"{label}_{ts}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


# ── Source 1: CoinGecko markets ────────────────────────────────────────────
def extract_markets() -> list[dict]:
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": TOP_N,
        "page": 1,
        "sparkline": "false",
        "price_change_percentage": "1h,24h,7d",
    }
    data = _get_json(COINGECKO_URL, params)
    if not isinstance(data, list) or not data:
        raise ValueError("markets: unexpected response shape")
    _dump("markets", data)
    log.info(f"markets: {len(data)} coins")
    return data


# ── Source 2: CoinGecko global metrics ──────────────────────────────────────
def extract_global() -> dict:
    data = _get_json(COINGECKO_GLOBAL)
    payload = data.get("data") if isinstance(data, dict) else None
    if not payload:
        raise ValueError("global: missing 'data' key")
    _dump("global", payload)
    log.info("global metrics fetched")
    return payload


# ── Source 3: CoinGecko trending coins ─────────────────────────────────────
def extract_trending() -> list[dict]:
    data = _get_json(COINGECKO_TRENDING)
    coins = data.get("coins", []) if isinstance(data, dict) else []
    _dump("trending", coins)
    log.info(f"trending: {len(coins)} coins")
    return coins


# ── Source 4: Alternative.me Fear & Greed Index ────────────────────────────
def extract_fear_greed() -> dict:
    data = _get_json(FEAR_GREED_URL)
    items = data.get("data", []) if isinstance(data, dict) else []
    if not items:
        raise ValueError("fear_greed: empty data")
    _dump("fear_greed", items[0])
    log.info(f"fear & greed: {items[0].get('value')} ({items[0].get('value_classification')})")
    return items[0]


if __name__ == "__main__":
    print("markets:", len(extract_markets()))
    print("global keys:", list(extract_global().keys())[:5])
    print("trending:", len(extract_trending()))
    print("fng:", extract_fear_greed())
