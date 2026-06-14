"""
Load layer — batched INSERTs for each source table.
"""
from sqlalchemy import text
from database import get_conn
from logger import get_logger

log = get_logger(__name__)

INSERT_MARKETS = text("""
INSERT INTO crypto_market
    (coin_id, symbol, name, image, current_price, market_cap, total_volume,
     price_change_1h, price_change_24h, price_change_7d, market_cap_rank,
     high_24h, low_24h, circulating_supply, ath, atl,
     volatility_score, extracted_at)
VALUES
    (:coin_id, :symbol, :name, :image, :current_price, :market_cap, :total_volume,
     :price_change_1h, :price_change_24h, :price_change_7d, :market_cap_rank,
     :high_24h, :low_24h, :circulating_supply, :ath, :atl,
     :volatility_score, :extracted_at);
""")

INSERT_GLOBAL = text("""
INSERT INTO global_metrics
    (active_cryptocurrencies, ongoing_icos, markets,
     total_market_cap_usd, total_volume_24h_usd,
     btc_dominance, eth_dominance, market_cap_change_24h, extracted_at)
VALUES
    (:active_cryptocurrencies, :ongoing_icos, :markets,
     :total_market_cap_usd, :total_volume_24h_usd,
     :btc_dominance, :eth_dominance, :market_cap_change_24h, :extracted_at);
""")

INSERT_FNG = text("""
INSERT INTO fear_greed_index
    (value, classification, sampled_at, extracted_at)
VALUES
    (:value, :classification, :sampled_at, :extracted_at);
""")

INSERT_TRENDING = text("""
INSERT INTO trending_coins
    (coin_id, name, symbol, market_cap_rank, score, thumb, extracted_at)
VALUES
    (:coin_id, :name, :symbol, :market_cap_rank, :score, :thumb, :extracted_at);
""")


def _exec_many(label: str, stmt, rows: list[dict]) -> int:
    if not rows:
        log.warning(f"{label}: no rows")
        return 0
    try:
        with get_conn() as conn:
            conn.execute(stmt, rows)
        log.info(f"{label}: loaded {len(rows)} rows")
        return len(rows)
    except Exception:
        log.exception(f"{label}: load failed")
        raise


def load_markets(rows: list[dict]) -> int:
    return _exec_many("markets", INSERT_MARKETS, rows)


def load_global(row: dict) -> int:
    return _exec_many("global", INSERT_GLOBAL, [row])


def load_trending(rows: list[dict]) -> int:
    return _exec_many("trending", INSERT_TRENDING, rows)


def load_fear_greed(row: dict) -> int:
    return _exec_many("fear_greed", INSERT_FNG, [row])
