"""
FastAPI backend — serves all analytics endpoints.

Run:
    uvicorn backend.main:app --reload --port 8000
"""
import sys
from pathlib import Path
from typing import Any
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

import analysis
from database import init_db, ping
from etl_pipeline import run_etl
from logger import get_logger

log = get_logger("api")

app = FastAPI(
    title="Crypto Analytics API",
    version="2.0.0",
    description="Multi-source crypto analytics (CoinGecko + Fear & Greed).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    try:
        init_db()
        log.info("API startup: DB ready")
    except Exception as e:
        log.error(f"API startup DB init failed: {e}")


def _records(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []
    df = df.copy()
    for col in df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns:
        df[col] = df[col].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return df.where(df.notna(), None).to_dict(orient="records")


def _scalarize(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, pd.Timestamp):
            out[k] = v.strftime("%Y-%m-%dT%H:%M:%SZ")
        elif pd.isna(v) if not isinstance(v, (list, dict)) else False:
            out[k] = None
        else:
            out[k] = v
    return out


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "db": "up" if ping() else "down",
        "time": datetime.utcnow().isoformat() + "Z",
    }


# ── markets ────────────────────────────────────────────────────────────────
@app.get("/api/kpis")
def kpis() -> dict:
    try:
        gainer = analysis.highest_gainer()
        volatile = analysis.most_volatile()
        return {
            "total_market_cap": analysis.total_market_value(),
            "average_market_cap": analysis.average_market_cap(),
            "average_price": analysis.average_price(),
            "total_volume_24h": analysis.total_volume_24h(),
            "highest_gainer": _scalarize(gainer) if gainer else {},
            "most_volatile": _scalarize(volatile) if volatile else {},
        }
    except Exception as e:
        log.exception("kpis failed")
        raise HTTPException(500, str(e))


@app.get("/api/snapshot")
def snapshot() -> list[dict]:
    return _records(analysis.latest_snapshot())


@app.get("/api/top-gainers")
def top_gainers(n: int = 5) -> list[dict]:
    return _records(analysis.top_gainers_24h(n))


@app.get("/api/top-losers")
def top_losers(n: int = 5) -> list[dict]:
    return _records(analysis.top_losers_24h(n))


@app.get("/api/top-market-cap")
def top_market_cap(n: int = 5) -> list[dict]:
    return _records(analysis.top_by_market_cap(n))


@app.get("/api/volatility")
def volatility(n: int = 10) -> list[dict]:
    return _records(analysis.volatility_ranking(n))


@app.get("/api/history/{coin_id}")
def history(coin_id: str, limit: int = 100) -> list[dict]:
    return _records(analysis.history(coin_id, limit))


# ── global / sentiment / trending ─────────────────────────────────────────
@app.get("/api/global")
def global_metrics() -> dict:
    g = analysis.latest_global()
    return _scalarize(g) if g else {}


@app.get("/api/global/history")
def global_history(limit: int = 50) -> list[dict]:
    return _records(analysis.global_history(limit))


@app.get("/api/sentiment")
def sentiment() -> dict:
    f = analysis.latest_fear_greed()
    return _scalarize(f) if f else {}


@app.get("/api/sentiment/history")
def sentiment_history(limit: int = 30) -> list[dict]:
    return _records(analysis.fear_greed_history(limit))


@app.get("/api/trending")
def trending(n: int = 10) -> list[dict]:
    return _records(analysis.latest_trending(n))


# ── ETL control ────────────────────────────────────────────────────────────
@app.post("/api/etl/run")
def trigger_etl(background_tasks: BackgroundTasks) -> dict:
    background_tasks.add_task(run_etl)
    return {"status": "scheduled", "message": "ETL run queued"}


# ── ML: PyCaret auto-training + buy recommendation ───────────────────────
from ml import predict as ml_predict


def _ensure_trained(horizon_steps: int, buy_threshold_pct: float = 0.5) -> None:
    """Train (or retrain) if no model exists for this horizon.
    If retraining fails but old models exist, keep using them."""
    meta = ml_predict.get_meta()
    current_horizon = meta.get("horizon_steps")
    if ml_predict.models_ready() and current_horizon == horizon_steps:
        return
    if not ml_predict.HAS_PYCARET:
        log.warning("PyCaret not installed. Reusing default metadata/leaderboards and running fallback models.")
        return
    from ml.train import train
    try:
        train(horizon_steps=horizon_steps, buy_threshold_pct=buy_threshold_pct)
    except RuntimeError as e:
        if ml_predict.models_ready():
            log.warning(f"Retrain failed ({e}); reusing existing models.")
            return
        raise


@app.get("/api/ml/status")
def ml_status() -> dict:
    return {
        "models_ready": ml_predict.models_ready(),
        "meta": ml_predict.get_meta(),
    }


@app.get("/api/ml/leaderboard")
def ml_leaderboard() -> dict:
    return ml_predict.get_leaderboard()


@app.get("/api/ml/coins")
def ml_coins() -> list[dict]:
    return ml_predict.list_coins()


@app.get("/api/ml/recommend/{coin_id}")
def ml_recommend(coin_id: str, horizon_steps: int = 12) -> dict:
    """Per-coin BUY / DON'T BUY signal + expected future price.
    PyCaret trains automatically on first call (or when horizon changes)."""
    try:
        _ensure_trained(horizon_steps)
        return ml_predict.recommend(coin_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        log.exception("recommend failed")
        raise HTTPException(500, str(e))
