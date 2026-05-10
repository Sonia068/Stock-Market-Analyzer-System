# src/backtest.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Vectorized Backtest Module
# Simulates a long-only SMA20/50 crossover strategy with fees.
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3
import uuid
import json
import datetime as dt

import numpy as np
import pandas as pd


def run_sma_backtest(
    db: str = "db/market.db",
    ticker: str = "AAPL",
    fee_bps: int = 5,
    start: str = None,
    end: str = None,
    fast: int = 20,
    slow: int = 50,
) -> dict:
    """
    Vectorized long-only SMA crossover backtest.
    - Goes LONG when fast SMA crosses ABOVE slow SMA.
    - Exits (FLAT) when fast SMA crosses BELOW slow SMA.
    - Applies round-trip transaction cost of fee_bps basis points.
    Returns a dict with PnL, Sharpe, MaxDD, trades, equity curve.
    """
    con = sqlite3.connect(db)
    df = pd.read_sql_query(
        f"""SELECT c.date, c.close, i.sma20, i.sma50
            FROM candles_daily c
            JOIN indicators_daily i
              ON i.ticker = c.ticker AND i.date = c.date
            WHERE c.ticker = ?
            ORDER BY c.date""",
        con, params=[ticker]
    )
    con.close()

    if start: df = df[df["date"] >= start]
    if end:   df = df[df["date"] <= end]
    df = df.dropna().reset_index(drop=True)

    if len(df) < 10:
        return {"error": "Not enough data for backtest."}

    # ── Signal ─────────────────────────────────────────────────────────────
    signal = (df["sma20"] > df["sma50"]).astype(int)   # 1 = long, 0 = flat
    pos    = signal.shift(1).fillna(0)                  # next-day position

    # ── Returns & Costs ────────────────────────────────────────────────────
    ret    = df["close"].pct_change().fillna(0.0)
    gross  = pos * ret
    turns  = (pos.diff().abs().fillna(0) > 0).astype(int)
    cost   = turns * (fee_bps / 10_000.0)
    net    = gross - cost

    # ── Equity Curve ───────────────────────────────────────────────────────
    equity = (1 + net).cumprod()
    pnl    = float(equity.iloc[-1] - 1)

    # ── Metrics ────────────────────────────────────────────────────────────
    roll   = equity.pct_change().fillna(0.0)
    sharpe = float(np.sqrt(252) * roll.mean() / (roll.std() + 1e-9))

    peak   = equity.cummax()
    dd     = float((equity / peak - 1).min())

    trades   = int(turns.sum())
    net_on_trade = net[turns == 1]
    win_rate = float((net_on_trade > 0).mean()) if trades else 0.0

    # Buy-and-hold for comparison
    bah_equity = (1 + ret).cumprod()
    bah_pnl    = float(bah_equity.iloc[-1] - 1)

    return {
        "ticker":    ticker,
        "fee_bps":   fee_bps,
        "fast_sma":  fast,
        "slow_sma":  slow,
        "pnl":       round(pnl * 100, 2),
        "max_dd":    round(dd * 100, 2),
        "sharpe":    round(sharpe, 3),
        "trades":    trades,
        "win_rate":  round(win_rate * 100, 2),
        "bah_pnl":   round(bah_pnl * 100, 2),
        "dates":     df["date"].tolist(),
        "equity":    equity.tolist(),
        "bah_equity": bah_equity.tolist(),
        "close":     df["close"].tolist(),
    }


def save_backtest(db: str, name: str, params: dict, ticker: str, stats: dict) -> str:
    """Persist backtest results to SQLite. Returns the new backtest ID."""
    con = sqlite3.connect(db)
    cur = con.cursor()
    bid = str(uuid.uuid4())
    cur.execute(
        """INSERT INTO backtests
           (id,name,params_json,start,end,ticker,pnl,max_dd,sharpe,trades,win_rate,created_at)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        (bid, name, json.dumps(params),
         stats["dates"][0] if stats.get("dates") else "",
         stats["dates"][-1] if stats.get("dates") else "",
         ticker,
         stats.get("pnl", 0), stats.get("max_dd", 0),
         stats.get("sharpe", 0), stats.get("trades", 0),
         stats.get("win_rate", 0),
         dt.datetime.utcnow().isoformat())
    )
    con.commit()
    con.close()
    return bid


def list_backtests(db: str = "db/market.db") -> pd.DataFrame:
    """Return all saved backtests."""
    con = sqlite3.connect(db)
    df = pd.read_sql_query("SELECT * FROM backtests ORDER BY created_at DESC", con)
    con.close()
    return df
