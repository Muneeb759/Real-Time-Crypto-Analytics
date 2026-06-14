"""
Analysis module — T-SQL aggregations across all source tables.
"""
import pandas as pd
from sqlalchemy import text
from database import engine

LATEST_CTE = """
WITH latest AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY coin_id ORDER BY extracted_at DESC) AS rn
    FROM crypto_market
)
"""


def _query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql_query(text(sql), conn, params=params or {})


# ── markets ────────────────────────────────────────────────────────────────
def top_gainers_24h(n: int = 5) -> pd.DataFrame:
    return _query(LATEST_CTE + """
        SELECT TOP (:n) name, symbol, image, current_price, price_change_24h
        FROM latest WHERE rn = 1 ORDER BY price_change_24h DESC;
    """, {"n": n})


def top_losers_24h(n: int = 5) -> pd.DataFrame:
    return _query(LATEST_CTE + """
        SELECT TOP (:n) name, symbol, image, current_price, price_change_24h
        FROM latest WHERE rn = 1 ORDER BY price_change_24h ASC;
    """, {"n": n})


def top_by_market_cap(n: int = 5) -> pd.DataFrame:
    return _query(LATEST_CTE + """
        SELECT TOP (:n) name, symbol, image, market_cap, current_price
        FROM latest WHERE rn = 1 ORDER BY market_cap DESC;
    """, {"n": n})


def average_market_cap() -> float:
    df = _query(LATEST_CTE +
                "SELECT AVG(CAST(market_cap AS FLOAT)) v FROM latest WHERE rn=1;")
    return float(df["v"].iloc[0] or 0.0)


def total_market_value() -> float:
    df = _query(LATEST_CTE +
                "SELECT SUM(CAST(market_cap AS FLOAT)) v FROM latest WHERE rn=1;")
    return float(df["v"].iloc[0] or 0.0)


def average_price() -> float:
    df = _query(LATEST_CTE +
                "SELECT AVG(current_price) v FROM latest WHERE rn=1;")
    return float(df["v"].iloc[0] or 0.0)


def total_volume_24h() -> float:
    df = _query(LATEST_CTE +
                "SELECT SUM(CAST(total_volume AS FLOAT)) v FROM latest WHERE rn=1;")
    return float(df["v"].iloc[0] or 0.0)


def volatility_ranking(n: int = 10) -> pd.DataFrame:
    return _query(LATEST_CTE + """
        SELECT TOP (:n) name, symbol, image, price_change_24h,
                        total_volume, volatility_score
        FROM latest WHERE rn = 1 ORDER BY volatility_score DESC;
    """, {"n": n})


def latest_snapshot() -> pd.DataFrame:
    return _query(LATEST_CTE + """
        SELECT id, coin_id, symbol, name, image, current_price, market_cap,
               total_volume, price_change_1h, price_change_24h, price_change_7d,
               market_cap_rank, high_24h, low_24h, circulating_supply,
               ath, atl, volatility_score, extracted_at
        FROM latest WHERE rn = 1 ORDER BY market_cap DESC;
    """)


def highest_gainer() -> dict:
    df = top_gainers_24h(1)
    return df.iloc[0].to_dict() if not df.empty else {}


def most_volatile() -> dict:
    df = volatility_ranking(1)
    return df.iloc[0].to_dict() if not df.empty else {}


def history(coin_id: str, limit: int = 100) -> pd.DataFrame:
    df = _query("""
        SELECT TOP (:limit) extracted_at, current_price, market_cap, total_volume,
                            price_change_24h, volatility_score
        FROM crypto_market
        WHERE coin_id = :coin_id
        ORDER BY extracted_at DESC;
    """, {"coin_id": coin_id, "limit": limit})
    return df.iloc[::-1].reset_index(drop=True)


# ── global ─────────────────────────────────────────────────────────────────
def latest_global() -> dict:
    df = _query("""
        SELECT TOP 1 *
        FROM global_metrics
        ORDER BY extracted_at DESC;
    """)
    return df.iloc[0].to_dict() if not df.empty else {}


def global_history(limit: int = 50) -> pd.DataFrame:
    df = _query("""
        SELECT TOP (:limit) extracted_at, total_market_cap_usd,
               total_volume_24h_usd, btc_dominance, eth_dominance
        FROM global_metrics
        ORDER BY extracted_at DESC;
    """, {"limit": limit})
    return df.iloc[::-1].reset_index(drop=True)


# ── fear & greed ───────────────────────────────────────────────────────────
def latest_fear_greed() -> dict:
    df = _query("""
        SELECT TOP 1 value, classification, sampled_at, extracted_at
        FROM fear_greed_index ORDER BY extracted_at DESC;
    """)
    return df.iloc[0].to_dict() if not df.empty else {}


def fear_greed_history(limit: int = 30) -> pd.DataFrame:
    df = _query("""
        SELECT TOP (:limit) value, classification, sampled_at
        FROM fear_greed_index ORDER BY sampled_at DESC;
    """, {"limit": limit})
    return df.iloc[::-1].reset_index(drop=True)


# ── trending ───────────────────────────────────────────────────────────────
def latest_trending(n: int = 10) -> pd.DataFrame:
    return _query("""
        WITH latest_run AS (
            SELECT TOP 1 extracted_at FROM trending_coins ORDER BY extracted_at DESC
        )
        SELECT TOP (:n) t.coin_id, t.name, t.symbol, t.market_cap_rank,
                        t.score, t.thumb, t.extracted_at
        FROM trending_coins t
        INNER JOIN latest_run lr ON t.extracted_at = lr.extracted_at
        ORDER BY t.score ASC;
    """, {"n": n})
