"""
PyCaret training — locally compares models on our data, keeps the best ONE
of each kind, and saves them to disk.

Tasks
-----
1. CLASSIFICATION  → "Should the user BUY this coin?"
   Target = 1 if the price went UP by more than `buy_threshold_pct`
   `horizon_steps` snapshots in the future, else 0.
   Best model is picked by **F1**.

2. REGRESSION       → "What is the expected price after the horizon?"
   Target = the same coin's `current_price` `horizon_steps` snapshots later.
   Best model is picked by **RMSE** (lower is better).

Both models share the same feature set so we only have to engineer once at
inference time.
"""
import json
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from database import engine
from logger import get_logger

log = get_logger("ml.train")

MODEL_DIR = Path("models")
MODEL_DIR.mkdir(exist_ok=True)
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
CLF_TARGET = "buy_signal"
REG_TARGET = "future_price"


def _engineer(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["intraday_range_pct"] = (
        (df["high_24h"] - df["low_24h"]) / df["current_price"].replace(0, pd.NA)
    ).fillna(0)
    df["price_vs_ath_pct"] = (
        (df["current_price"] - df["ath"]) / df["ath"].replace(0, pd.NA)
    ).fillna(0)
    return df


def _build_dataset(horizon_steps: int, buy_threshold_pct: float,
                   limit: int) -> pd.DataFrame:
    """
    Build supervised dataset by joining each row with its same-coin row
    `horizon_steps` snapshots in the future.
    """
    sql = text("""
        SELECT TOP (:limit)
            coin_id, current_price, market_cap, total_volume,
            price_change_1h, price_change_24h, price_change_7d,
            market_cap_rank, high_24h, low_24h, circulating_supply,
            ath, atl, volatility_score, extracted_at
        FROM crypto_market
        ORDER BY coin_id, extracted_at;
    """)
    with engine.connect() as conn:
        df = pd.read_sql_query(sql, conn, params={"limit": limit})
    log.info(f"Pulled {len(df)} rows from crypto_market")
    if df.empty:
        return df

    df = df.sort_values(["coin_id", "extracted_at"]).reset_index(drop=True)
    df["future_price"] = df.groupby("coin_id")["current_price"].shift(-horizon_steps)
    df["future_change_pct"] = (
        (df["future_price"] - df["current_price"]) / df["current_price"] * 100
    )
    df["buy_signal"] = (df["future_change_pct"] > buy_threshold_pct).astype(int)
    df = _engineer(df)
    df = df.dropna(subset=["future_price"])
    keep = FEATURES + [CLF_TARGET, REG_TARGET]
    df = df[keep].fillna(0)
    return df


def _train_classifier(df: pd.DataFrame) -> dict:
    from pycaret.classification import (
        setup, compare_models, pull, finalize_model, save_model,
    )
    log.info("Training classifier (BUY signal)…")
    setup(
        data=df.drop(columns=[REG_TARGET]),
        target=CLF_TARGET,
        session_id=42, verbose=False, train_size=0.8, fold=5,
        log_experiment=False, html=False,
    )
    best = compare_models(sort="F1", n_select=1, verbose=False)
    board = pull()
    final = finalize_model(best)
    save_model(final, str(CLF_PATH))
    top = board.sort_values("F1", ascending=False).iloc[0]
    return {
        "best_model": str(top.get("Model", type(best).__name__)),
        "f1": float(top["F1"]),
        "accuracy": float(top.get("Accuracy", 0.0)),
        "auc": float(top.get("AUC", 0.0)),
        "leaderboard": board.reset_index().to_dict(orient="records"),
    }


def _train_regressor(df: pd.DataFrame) -> dict:
    from pycaret.regression import (
        setup, compare_models, pull, finalize_model, save_model,
    )
    log.info("Training regressor (expected price)…")
    setup(
        data=df.drop(columns=[CLF_TARGET]),
        target=REG_TARGET,
        session_id=42, verbose=False, train_size=0.8, fold=5,
        log_experiment=False, html=False,
    )
    best = compare_models(sort="RMSE", n_select=1, verbose=False)
    board = pull()
    final = finalize_model(best)
    save_model(final, str(REG_PATH))
    top = board.sort_values("RMSE", ascending=True).iloc[0]
    return {
        "best_model": str(top.get("Model", type(best).__name__)),
        "rmse": float(top["RMSE"]),
        "mae": float(top.get("MAE", 0.0)),
        "r2": float(top.get("R2", 0.0)),
        "leaderboard": board.reset_index().to_dict(orient="records"),
    }


def train(horizon_steps: int = 12, buy_threshold_pct: float = 0.5,
          limit: int = 15000, etl_interval_min: int = 5) -> dict:
    """
    Train both models and persist them.

    horizon_steps      — how many ETL snapshots ahead we predict.
    buy_threshold_pct  — minimum % gain over the horizon to count as BUY.
    """
    df = _build_dataset(horizon_steps, buy_threshold_pct, limit)
    MIN_ROWS = 20
    if len(df) < MIN_ROWS:
        raise RuntimeError(
            f"Not enough labelled rows ({len(df)} < {MIN_ROWS}). "
            "Let the ETL collect more snapshots, then retry."
        )
    if len(df) < 200:
        log.warning(
            f"Training with only {len(df)} rows — results may be noisy. "
            "Aim for 200+ snapshots per coin for stable models."
        )
    if df[CLF_TARGET].nunique() < 2:
        raise RuntimeError(
            "BUY-signal target has only one class. "
            "Lower buy_threshold_pct or wait for more volatility."
        )
    log.info(f"Training set shape: {df.shape}")

    clf = _train_classifier(df)
    reg = _train_regressor(df)

    horizon_minutes = horizon_steps * etl_interval_min
    meta = {
        "horizon_steps": int(horizon_steps),
        "horizon_minutes": int(horizon_minutes),
        "buy_threshold_pct": float(buy_threshold_pct),
        "rows_used": int(len(df)),
        "features": FEATURES,
        "classifier": {
            "best_model": clf["best_model"],
            "f1": clf["f1"],
            "accuracy": clf["accuracy"],
            "auc": clf["auc"],
        },
        "regressor": {
            "best_model": reg["best_model"],
            "rmse": reg["rmse"],
            "mae": reg["mae"],
            "r2": reg["r2"],
        },
        "trained_at": pd.Timestamp.utcnow().isoformat(),
    }
    META_PATH.write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    LEADERBOARD_PATH.write_text(
        json.dumps(
            {"classifier": clf["leaderboard"], "regressor": reg["leaderboard"]},
            default=str, indent=2,
        ),
        encoding="utf-8",
    )
    log.info(
        f"Done. CLF={meta['classifier']['best_model']} F1={meta['classifier']['f1']:.4f} | "
        f"REG={meta['regressor']['best_model']} RMSE={meta['regressor']['rmse']:.4f}"
    )
    return meta


if __name__ == "__main__":
    print(json.dumps(train(), indent=2, default=str))
