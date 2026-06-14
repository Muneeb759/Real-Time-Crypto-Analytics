"""
DB bootstrap + verification for all tables.

Usage:
    python init_db.py
"""
import sys
from sqlalchemy import text
from config import ODBC_DRIVER, DB_SERVER, DB_NAME, ODBC_CONNECTION_STRING
from database import engine, init_db
from logger import get_logger

log = get_logger(__name__)

EXPECTED = {
    "crypto_market": {
        "id", "coin_id", "symbol", "name", "current_price",
        "market_cap", "total_volume", "price_change_24h",
        "market_cap_rank", "volatility_score", "extracted_at",
    },
    "global_metrics": {
        "id", "total_market_cap_usd", "total_volume_24h_usd",
        "btc_dominance", "eth_dominance", "extracted_at",
    },
    "fear_greed_index": {"id", "value", "classification", "extracted_at"},
    "trending_coins": {"id", "coin_id", "name", "symbol", "extracted_at"},
}


def check_connection() -> None:
    log.info(f"ODBC driver : {ODBC_DRIVER}")
    log.info(f"Server      : {DB_SERVER}")
    log.info(f"Database    : {DB_NAME}")
    log.info(f"ODBC conn   : {ODBC_CONNECTION_STRING}")
    try:
        with engine.connect() as conn:
            row = conn.execute(text(
                "SELECT @@VERSION v, DB_NAME() db, SUSER_SNAME() u"
            )).mappings().first()
        log.info(f"✓ Connected as {row['u']} to DB={row['db']}")
        log.info(f"  {row['v'].splitlines()[0]}")
    except Exception as e:
        log.error(f"✗ Cannot connect: {e}")
        sys.exit(1)


def verify() -> bool:
    ok = True
    with engine.connect() as conn:
        for tbl, expected_cols in EXPECTED.items():
            rows = conn.execute(text("""
                SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_NAME = :t;
            """), {"t": tbl}).scalars().all()
            actual = set(rows)
            if not actual:
                log.error(f"✗ Table missing: {tbl}")
                ok = False
                continue
            missing = expected_cols - actual
            if missing:
                log.error(f"✗ {tbl}: missing columns {missing}")
                ok = False
            else:
                log.info(f"  ✓ {tbl} ({len(actual)} columns)")
            count = conn.execute(
                text(f"SELECT COUNT(*) FROM {tbl};")
            ).scalar()
            log.info(f"    rows: {count}")
    return ok


def main() -> None:
    log.info("=== Init & verify ===")
    check_connection()
    init_db()
    if verify():
        log.info("✓ Schema verification PASSED")
    else:
        log.error("✗ Schema verification FAILED")
        sys.exit(2)


if __name__ == "__main__":
    main()
