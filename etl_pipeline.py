"""
ETL orchestrator — runs all four extract→transform→load chains.

Sources are independent: a failure in one does not stop the others.
"""
import sys
import time
from apscheduler.schedulers.blocking import BlockingScheduler
from config import ETL_INTERVAL_MINUTES
from database import init_db
import extract
import transform
import load
from logger import get_logger

log = get_logger(__name__)


def _run_step(name: str, fn) -> None:
    try:
        fn()
    except Exception:
        log.exception(f"step {name} failed")


def _markets():
    raw = extract.extract_markets()
    rows = transform.transform_markets(raw)
    load.load_markets(rows)


def _global_metrics():
    raw = extract.extract_global()
    row = transform.transform_global(raw)
    load.load_global(row)


def _trending():
    raw = extract.extract_trending()
    rows = transform.transform_trending(raw)
    load.load_trending(rows)


def _fear_greed():
    raw = extract.extract_fear_greed()
    row = transform.transform_fear_greed(raw)
    load.load_fear_greed(row)


def run_etl() -> None:
    started = time.time()
    log.info("=== ETL run started ===")
    _run_step("markets", _markets)
    _run_step("global", _global_metrics)
    _run_step("trending", _trending)
    _run_step("fear_greed", _fear_greed)
    log.info(f"=== ETL run done in {time.time()-started:.2f}s ===")


def main(once: bool = False) -> None:
    init_db()
    run_etl()
    if once:
        return
    sched = BlockingScheduler(timezone="UTC")
    sched.add_job(
        run_etl, "interval", minutes=ETL_INTERVAL_MINUTES,
        id="crypto_etl", max_instances=1, coalesce=True,
    )
    log.info(f"Scheduler started; interval={ETL_INTERVAL_MINUTES}min")
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Scheduler stopped")


if __name__ == "__main__":
    main(once="--once" in sys.argv)
