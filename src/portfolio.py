# src/portfolio.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Portfolio Accounting Module
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3
import uuid
import datetime as dt
import pandas as pd


def add_transaction(db: str, ticker: str, side: str,
                    qty: float, price: float, fees: float = 0.0) -> str:
    """Add a BUY or SELL transaction. Returns the transaction ID."""
    tid = str(uuid.uuid4())
    con = sqlite3.connect(db)
    con.execute(
        "INSERT INTO portfolio_tx(id,ticker,ts,side,qty,price,fees) VALUES(?,?,?,?,?,?,?)",
        (tid, ticker.upper(), dt.datetime.utcnow().isoformat(), side.upper(), qty, price, fees)
    )
    con.commit()
    con.close()
    return tid


def positions(db: str = "db/market.db") -> pd.DataFrame:
    """Aggregate transactions into current net positions with average cost."""
    con = sqlite3.connect(db)
    tx = pd.read_sql_query("SELECT * FROM portfolio_tx ORDER BY ts", con)
    con.close()
    if tx.empty:
        return pd.DataFrame(columns=["ticker", "qty", "avg_cost"])
    tx["signed_qty"] = tx.apply(
        lambda r: r["qty"] if r["side"] == "BUY" else -r["qty"], axis=1
    )
    pos = (tx.groupby("ticker", as_index=False)
             .agg(qty=("signed_qty", "sum"), avg_cost=("price", "mean")))
    return pos[pos["qty"] != 0].reset_index(drop=True)


def portfolio_summary(db: str, latest_prices: dict) -> pd.DataFrame:
    """
    Combine positions with latest close prices to compute P&L.
    latest_prices: {ticker: close_price}
    """
    pos = positions(db)
    if pos.empty:
        return pos
    pos["latest_price"]  = pos["ticker"].map(latest_prices)
    pos["market_value"]  = pos["qty"] * pos["latest_price"]
    pos["cost_basis"]    = pos["qty"] * pos["avg_cost"]
    pos["unrealized_pnl"]= pos["market_value"] - pos["cost_basis"]
    pos["pnl_pct"]       = (pos["unrealized_pnl"] / pos["cost_basis"]) * 100
    return pos
