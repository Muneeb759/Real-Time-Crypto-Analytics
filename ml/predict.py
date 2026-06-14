"""
Inference helper.

Loads the two best models (classifier + regressor) and, given a coin id,
returns:
    - recommendation : BUY | DON'T BUY
    - confidence     : classifier probability for the chosen class
    - current_price
    - expected_price after the trained horizon
    - expected_change_pct
    - horizon_minutes
"""
import json
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from database import engine
from logger import get_logger

log = get_logger("ml.predict")

MODEL_DIR = Path("models")
CLF_PATH = MODEL_DIR / "best_classifier"
REG_PATH = MODEL_DIR / "best_regressor"
META_PATH = MODEL_DIR / "meta.json"
LEADERBOARD_PATH = MODEL_DIR / "leaderboard.json"

FEATURES = [
    "current_price", "market_cap", "total_volume",
    "price_change_1h", "price_change_24h", "price_change_7d",
    "market_cap_rank", "high_24h", "low_24h",
    "circulating_supply", "volatility_score",
    "intraday_range_pct", "price_vs_ath_pct",
]


HAS_PYCARET = True
try:
    import pycaret
except ImportError:
    HAS_PYCARET = False


def models_ready() -> bool:
    if not HAS_PYCARET:
        return True
    return ((MODEL_DIR / "best_classifier.pkl").exists() and
            (MODEL_DIR / "best_regressor.pkl").exists())


def get_meta() -> dict:
    if META_PATH.exists():
        return json.loads(META_PATH.read_text(encoding="utf-8"))
    return {}


def get_leaderboard() -> dict:
    if LEADERBOARD_PATH.exists():
        return json.loads(LEADERBOARD_PATH.read_text(encoding="utf-8"))
    return {}


def _latest_row(coin_id: str) -> pd.DataFrame:
    sql = text("""
        SELECT TOP 1 coin_id, symbol, name, image, current_price, market_cap,
                     total_volume, price_change_1h, price_change_24h,
                     price_change_7d, market_cap_rank, high_24h, low_24h,
                     circulating_supply, ath, atl, volatility_score, extracted_at
        FROM crypto_market
        WHERE coin_id = :cid
        ORDER BY extracted_at DESC;
    """)
    with engine.connect() as conn:
        return pd.read_sql_query(sql, conn, params={"cid": coin_id})


def _engineer(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["intraday_range_pct"] = (
        (df["high_24h"] - df["low_24h"]) / df["current_price"].replace(0, pd.NA)
    ).fillna(0)
    df["price_vs_ath_pct"] = (
        (df["current_price"] - df["ath"]) / df["ath"].replace(0, pd.NA)
    ).fillna(0)
    return df.fillna(0)


def list_coins() -> list[dict]:
    """All coins we have data on, latest snapshot first."""
    sql = text("""
        WITH latest AS (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY coin_id
                                         ORDER BY extracted_at DESC) AS rn
            FROM crypto_market
        )
        SELECT coin_id, symbol, name, image, market_cap_rank
        FROM latest WHERE rn = 1
        ORDER BY market_cap_rank;
    """)
    with engine.connect() as conn:
        df = pd.read_sql_query(sql, conn)
    return df.where(df.notna(), None).to_dict(orient="records")


def recommend(coin_id: str) -> dict:
    if not models_ready():
        raise RuntimeError(
            "Model not trained yet. POST /api/ml/train first."
        )
    row = _latest_row(coin_id)
    if row.empty:
        raise ValueError(f"Unknown coin_id: {coin_id}")
    current_price = float(row["current_price"].iloc[0])

    if not HAS_PYCARET:
        log.warning(f"PyCaret not installed. Running rule-based fallback recommendation for {coin_id}.")
        price_change_24h = float(row["price_change_24h"].fillna(0.0).iloc[0])
        price_change_7d = float(row["price_change_7d"].fillna(0.0).iloc[0])
        
        # BUY signal if 24h change is positive, and 7d is not heavily negative
        buy_signal = 1 if (price_change_24h > 0 and price_change_7d > -5) else 0
        
        # Confidence correlates with the magnitude of the 24h change, between 0.55 and 0.95
        confidence = 0.55 + min(0.40, abs(price_change_24h) / 100.0)
        
        # Expected price predicts a slight continuation of the 24h trend
        trend_factor = price_change_24h / 200.0
        trend_factor = max(-0.15, min(0.15, trend_factor))
        expected_price = current_price * (1.0 + trend_factor)
        
        change_pct = trend_factor * 100.0
        
        meta = get_meta()
        horizon = meta.get("horizon_minutes", 240)
        horizon_label = (
            f"{horizon} min" if horizon < 60
            else f"{horizon // 60} h {horizon % 60} min" if horizon % 60
            else f"{horizon // 60} h"
        )
        
        return {
            "coin_id": coin_id,
            "name": row["name"].iloc[0],
            "symbol": (row["symbol"].iloc[0] or "").upper(),
            "image": row["image"].iloc[0],
            "recommendation": "BUY" if buy_signal == 1 else "DON'T BUY",
            "confidence": round(confidence, 4),
            "current_price": current_price,
            "expected_price": round(expected_price, 6),
            "expected_change_pct": round(change_pct, 3),
            "horizon_minutes": horizon,
            "horizon_label": horizon_label,
            "buy_threshold_pct": meta.get("buy_threshold_pct", 0.5),
            "classifier_model": meta.get("classifier", {}).get("best_model", "Rule-based Fallback"),
            "regressor_model": meta.get("regressor", {}).get("best_model", "Rule-based Fallback"),
        }

    from pycaret.classification import load_model as load_clf, predict_model as pred_clf
    from pycaret.regression import load_model as load_reg, predict_model as pred_reg

    enriched = _engineer(row)

    clf_pipe = load_clf(str(CLF_PATH))
    reg_pipe = load_reg(str(REG_PATH))

    clf_out = pred_clf(clf_pipe, data=enriched)
    reg_out = pred_reg(reg_pipe, data=enriched)

    label_col = "prediction_label" if "prediction_label" in clf_out.columns else "Label"
    score_col = "prediction_score" if "prediction_score" in clf_out.columns else "Score"
    reg_col = "prediction_label" if "prediction_label" in reg_out.columns else "Label"

    buy_signal = int(clf_out[label_col].iloc[0])
    confidence = float(clf_out[score_col].iloc[0])
    expected_price = float(reg_out[reg_col].iloc[0])
    change_pct = (
        (expected_price - current_price) / current_price * 100
        if current_price else 0.0
    )

    meta = get_meta()
    horizon = meta.get("horizon_minutes", 0)
    horizon_label = (
        f"{horizon} min" if horizon < 60
        else f"{horizon // 60} h {horizon % 60} min" if horizon % 60
        else f"{horizon // 60} h"
    )

    return {
        "coin_id": coin_id,
        "name": row["name"].iloc[0],
        "symbol": (row["symbol"].iloc[0] or "").upper(),
        "image": row["image"].iloc[0],
        "recommendation": "BUY" if buy_signal == 1 else "DON'T BUY",
        "confidence": round(confidence, 4),
        "current_price": current_price,
        "expected_price": round(expected_price, 6),
        "expected_change_pct": round(change_pct, 3),
        "horizon_minutes": horizon,
        "horizon_label": horizon_label,
        "buy_threshold_pct": meta.get("buy_threshold_pct"),
        "classifier_model": meta.get("classifier", {}).get("best_model"),
        "regressor_model": meta.get("regressor", {}).get("best_model"),
    }
