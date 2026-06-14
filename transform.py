"""
Transform layer — clean and shape raw API payloads for the warehouse.
"""
from datetime import datetime, timezone
from logger import get_logger

log = get_logger(__name__)


def _num(v, cast):
    if v is None:
        return None
    try:
        return cast(v)
    except (ValueError, TypeError):
        return None


# ── markets ────────────────────────────────────────────────────────────────
REQUIRED_MARKET = ("id", "symbol", "name")


def transform_markets(records: list[dict]) -> list[dict]:
    extracted_at = datetime.utcnow()
    out: list[dict] = []
    for r in records:
        if not all(r.get(k) for k in REQUIRED_MARKET):
            continue
        price = _num(r.get("current_price"), float)
        market_cap = _num(r.get("market_cap"), int)
        volume = _num(r.get("total_volume"), int)
        change_24h = _num(r.get("price_change_percentage_24h"), float)
        change_1h = _num(r.get("price_change_percentage_1h_in_currency"), float)
        change_7d = _num(r.get("price_change_percentage_7d_in_currency"), float)
        if change_24h is None:
            change_24h = _num(r.get("price_change_24h"), float)
        rank = _num(r.get("market_cap_rank"), int)
        high_24h = _num(r.get("high_24h"), float)
        low_24h = _num(r.get("low_24h"), float)
        circ = _num(r.get("circulating_supply"), float)
        ath = _num(r.get("ath"), float)
        atl = _num(r.get("atl"), float)

        if price is None or market_cap is None:
            continue

        volatility = abs(change_24h or 0.0) * (volume or 0)

        out.append({
            "coin_id": r["id"],
            "symbol": (r.get("symbol") or "").lower(),
            "name": r["name"],
            "image": r.get("image"),
            "current_price": price,
            "market_cap": market_cap,
            "total_volume": volume or 0,
            "price_change_1h": change_1h or 0.0,
            "price_change_24h": change_24h or 0.0,
            "price_change_7d": change_7d or 0.0,
            "market_cap_rank": rank,
            "high_24h": high_24h,
            "low_24h": low_24h,
            "circulating_supply": circ,
            "ath": ath,
            "atl": atl,
            "volatility_score": volatility,
            "extracted_at": extracted_at,
        })
    log.info(f"transformed markets: {len(out)}/{len(records)}")
    return out


# ── global ─────────────────────────────────────────────────────────────────
def transform_global(payload: dict) -> dict:
    tmc = payload.get("total_market_cap", {}) or {}
    tvol = payload.get("total_volume", {}) or {}
    mcp = payload.get("market_cap_percentage", {}) or {}
    return {
        "active_cryptocurrencies": _num(payload.get("active_cryptocurrencies"), int),
        "ongoing_icos": _num(payload.get("ongoing_icos"), int),
        "markets": _num(payload.get("markets"), int),
        "total_market_cap_usd": _num(tmc.get("usd"), float),
        "total_volume_24h_usd": _num(tvol.get("usd"), float),
        "btc_dominance": _num(mcp.get("btc"), float),
        "eth_dominance": _num(mcp.get("eth"), float),
        "market_cap_change_24h": _num(
            payload.get("market_cap_change_percentage_24h_usd"), float
        ),
        "extracted_at": datetime.utcnow(),
    }


# ── trending ───────────────────────────────────────────────────────────────
def transform_trending(records: list[dict]) -> list[dict]:
    extracted_at = datetime.utcnow()
    out = []
    for entry in records:
        item = entry.get("item", {}) if isinstance(entry, dict) else {}
        if not item.get("id"):
            continue
        out.append({
            "coin_id": item.get("id"),
            "name": item.get("name"),
            "symbol": (item.get("symbol") or "").lower(),
            "market_cap_rank": _num(item.get("market_cap_rank"), int),
            "score": _num(item.get("score"), int),
            "thumb": item.get("thumb"),
            "extracted_at": extracted_at,
        })
    log.info(f"transformed trending: {len(out)}")
    return out


# ── fear & greed ───────────────────────────────────────────────────────────
def transform_fear_greed(item: dict) -> dict:
    ts = _num(item.get("timestamp"), int)
    sampled_at = (
        datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)
        if ts else datetime.utcnow()
    )
    return {
        "value": _num(item.get("value"), int),
        "classification": item.get("value_classification") or "",
        "sampled_at": sampled_at,
        "extracted_at": datetime.utcnow(),
    }
