"""
Historical dataset importer.
Reads all CSV files from dataset/ directory, computes features to align with the
crypto_market schema, and bulk inserts them into SQL Server.
"""
import os
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from database import engine, init_db
from logger import get_logger

log = get_logger("dataset_importer")

SYMBOL_MAP = {
    "bitcoin": "btc",
    "ethereum": "eth",
    "tether": "usdt",
    "binancecoin": "bnb",
    "usd-coin": "usdc",
    "ripple": "xrp",
    "cardano": "ada",
    "dogecoin": "doge",
    "solana": "sol",
    "polkadot": "dot",
    "dai": "dai",
    "tron": "trx",
    "uniswap": "uni",
    "litecoin": "ltc",
    "chainlink": "link",
    "stellar": "xlm",
    "ethereum-classic": "etc",
    "monero": "xmr",
    "vechain": "vet",
    "filecoin": "fil",
    "eos": "eos",
    "tezos": "xtz",
    "theta-token": "theta",
    "algorand": "algo",
    "bitcoin-cash": "bch",
    "cosmos": "atom",
    "decentraland": "mana",
    "the-sandbox": "sand",
    "hedera-hashgraph": "hbar",
    "okb": "okb",
    "near": "near",
    "avalanche-2": "avax",
    "crypto-com-chain": "cro",
    "staked-ether": "steth",
    "wrapped-bitcoin": "wbtc",
    "apecoin": "ape",
    "lido-dao": "ldo",
    "internet-computer": "icp",
    "ftx-token": "ftt",
    "frax": "frax",
    "flow": "flow",
    "chiliz": "chz",
    "quant-network": "qnt",
    "axie-infinity": "axs",
    "binance-usd": "busd",
    "leo-token": "leo",
    "chain-2": "xcn",
    "terra-luna": "lunc",
    "shiba-inu": "shib"
}

def main():
    dataset_dir = Path("dataset")
    if not dataset_dir.exists():
        log.error("Dataset folder not found!")
        return

    csv_files = list(dataset_dir.glob("*.csv"))
    if not csv_files:
        log.error("No CSV files found in dataset/ folder!")
        return

    log.info(f"Ensuring database schema is ready...")
    init_db()

    all_dfs = []

    log.info(f"Parsing {len(csv_files)} CSV files...")
    for path in csv_files:
        log.info(f"Processing {path.name}...")
        df = pd.read_csv(path)
        
        # Ensure correct columns exist
        required_cols = {"date", "price", "total_volume", "market_cap", "coin_name"}
        if not required_cols.issubset(df.columns):
            log.warning(f"Skipping {path.name} — missing columns.")
            continue

        # Clean dates
        df["extracted_at"] = pd.to_datetime(df["date"])
        df = df.sort_values("extracted_at").reset_index(drop=True)

        coin_id = df["coin_name"].iloc[0]
        symbol = SYMBOL_MAP.get(coin_id, coin_id[:4].lower())
        name = coin_id.replace("-", " ").title()

        # Build feature set
        df["coin_id"] = coin_id
        df["symbol"] = symbol
        df["name"] = name
        df["image"] = None
        df["current_price"] = df["price"]
        df["total_volume"] = df["total_volume"].fillna(0).astype("int64")
        df["market_cap"] = df["market_cap"].fillna(0).astype("int64")
        df["price_change_1h"] = 0.0
        
        # Calculate daily & weekly percent change
        df["price_change_24h"] = df["current_price"].pct_change().fillna(0.0) * 100
        df["price_change_7d"] = df["current_price"].pct_change(7).fillna(0.0) * 100

        # Approximation of high/low limits
        df["high_24h"] = df["current_price"]
        df["low_24h"] = df["current_price"]

        # ATH / ATL running metrics
        df["ath"] = df["current_price"].cummax()
        df["atl"] = df["current_price"].cummin()

        # Circulating supply
        df["circulating_supply"] = (df["market_cap"] / df["current_price"].replace(0, pd.NA)).fillna(0.0)

        # Daily volatility score
        df["volatility_score"] = df["price_change_24h"].abs() * df["total_volume"]

        # Drop helper columns
        df = df.drop(columns=["date", "price", "coin_name"])
        all_dfs.append(df)

    if not all_dfs:
        log.error("No data could be parsed from the CSV files.")
        return

    # Combine all coin datasets
    log.info("Combining datasets...")
    full_df = pd.concat(all_dfs, ignore_index=True)

    # Compute daily market cap ranking cross-sectionally
    log.info("Calculating market cap ranks...")
    full_df["market_cap_rank"] = (
        full_df.groupby("extracted_at")["market_cap"]
        .rank(ascending=False, method="first")
        .astype(int)
    )

    # Drop duplicates if any
    full_df = full_df.drop_duplicates(subset=["coin_id", "extracted_at"])

    # Align columns with db table
    db_cols = [
        "coin_id", "symbol", "name", "image", "current_price", "market_cap",
        "total_volume", "price_change_1h", "price_change_24h", "price_change_7d",
        "market_cap_rank", "high_24h", "low_24h", "circulating_supply", "ath",
        "atl", "volatility_score", "extracted_at"
    ]
    full_df = full_df[db_cols]

    log.info(f"Bulk loading {len(full_df)} records to crypto_market table...")
    try:
        # Load in chunks to prevent packet size limits
        full_df.to_sql(
            "crypto_market",
            con=engine,
            if_exists="append",
            index=False,
            chunksize=5000,
            method=None
        )
        log.info("✓ CSV Ingestion complete!")
    except Exception as e:
        log.error(f"Inflow failed: {e}")

if __name__ == "__main__":
    main()
