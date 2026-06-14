"""
SQL Server data layer with extended schema for multi-source analytics.

Tables:
    crypto_market       — per-coin price/volume/market data per ETL run
    global_metrics      — total market cap, dominance, active cryptos
    fear_greed_index    — market sentiment index
    trending_coins      — CoinGecko trending list
"""
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from config import SQLALCHEMY_URL
from logger import get_logger

log = get_logger(__name__)

engine = create_engine(
    SQLALCHEMY_URL,
    pool_pre_ping=True,
    fast_executemany=True,
    future=True,
)


@contextmanager
def get_conn():
    with engine.begin() as conn:
        yield conn


DDL_STATEMENTS = [
    # crypto_market ───────────────────────────────────────────────────────
    """
    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'crypto_market')
    BEGIN
        CREATE TABLE crypto_market (
            id                  INT IDENTITY(1,1) PRIMARY KEY,
            coin_id             NVARCHAR(100) NOT NULL,
            symbol              NVARCHAR(50),
            name                NVARCHAR(200),
            image               NVARCHAR(500),
            current_price       FLOAT,
            market_cap          BIGINT,
            total_volume        BIGINT,
            price_change_1h     FLOAT,
            price_change_24h    FLOAT,
            price_change_7d     FLOAT,
            market_cap_rank     INT,
            high_24h            FLOAT,
            low_24h             FLOAT,
            circulating_supply  FLOAT,
            ath                 FLOAT,
            atl                 FLOAT,
            volatility_score    FLOAT,
            extracted_at        DATETIME2 NOT NULL
        );
    END
    """,
    # add columns to legacy installs
    """
    IF COL_LENGTH('crypto_market', 'image') IS NULL
        ALTER TABLE crypto_market ADD image NVARCHAR(500) NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'price_change_1h') IS NULL
        ALTER TABLE crypto_market ADD price_change_1h FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'price_change_7d') IS NULL
        ALTER TABLE crypto_market ADD price_change_7d FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'high_24h') IS NULL
        ALTER TABLE crypto_market ADD high_24h FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'low_24h') IS NULL
        ALTER TABLE crypto_market ADD low_24h FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'circulating_supply') IS NULL
        ALTER TABLE crypto_market ADD circulating_supply FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'ath') IS NULL
        ALTER TABLE crypto_market ADD ath FLOAT NULL;
    """,
    """
    IF COL_LENGTH('crypto_market', 'atl') IS NULL
        ALTER TABLE crypto_market ADD atl FLOAT NULL;
    """,
    # indexes
    """
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_crypto_coin_id'
                   AND object_id=OBJECT_ID('crypto_market'))
        CREATE INDEX idx_crypto_coin_id ON crypto_market(coin_id);
    """,
    """
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='idx_crypto_extracted_at'
                   AND object_id=OBJECT_ID('crypto_market'))
        CREATE INDEX idx_crypto_extracted_at ON crypto_market(extracted_at DESC);
    """,
    """
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='uq_crypto_coin_extracted'
                   AND object_id=OBJECT_ID('crypto_market'))
        CREATE UNIQUE INDEX uq_crypto_coin_extracted
            ON crypto_market(coin_id, extracted_at)
            WITH (IGNORE_DUP_KEY = ON);
    """,
    # global_metrics ──────────────────────────────────────────────────────
    """
    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name='global_metrics')
    BEGIN
        CREATE TABLE global_metrics (
            id                          INT IDENTITY(1,1) PRIMARY KEY,
            active_cryptocurrencies     INT,
            ongoing_icos                INT,
            markets                     INT,
            total_market_cap_usd        FLOAT,
            total_volume_24h_usd        FLOAT,
            btc_dominance               FLOAT,
            eth_dominance               FLOAT,
            market_cap_change_24h       FLOAT,
            extracted_at                DATETIME2 NOT NULL
        );
        CREATE INDEX idx_global_extracted_at ON global_metrics(extracted_at DESC);
    END
    """,
    # fear_greed_index ────────────────────────────────────────────────────
    """
    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name='fear_greed_index')
    BEGIN
        CREATE TABLE fear_greed_index (
            id              INT IDENTITY(1,1) PRIMARY KEY,
            value           INT,
            classification  NVARCHAR(50),
            sampled_at      DATETIME2,
            extracted_at    DATETIME2 NOT NULL
        );
        CREATE INDEX idx_fng_sampled_at ON fear_greed_index(sampled_at DESC);
    END
    """,
    # trending_coins ──────────────────────────────────────────────────────
    """
    IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name='trending_coins')
    BEGIN
        CREATE TABLE trending_coins (
            id              INT IDENTITY(1,1) PRIMARY KEY,
            coin_id         NVARCHAR(100),
            name            NVARCHAR(200),
            symbol          NVARCHAR(50),
            market_cap_rank INT,
            score           INT,
            thumb           NVARCHAR(500),
            extracted_at    DATETIME2 NOT NULL
        );
        CREATE INDEX idx_trending_extracted_at ON trending_coins(extracted_at DESC);
    END
    """,
]


def init_db() -> None:
    with get_conn() as conn:
        for stmt in DDL_STATEMENTS:
            conn.execute(text(stmt))
    log.info("Schema ensured for all tables (SQL Server)")


def ping() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        log.error(f"DB ping failed: {e}")
        return False


if __name__ == "__main__":
    init_db()
