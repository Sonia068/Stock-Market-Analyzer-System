# src/indicators.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Technical Indicators Module
# Computes SMA, RSI, MACD, Bollinger Bands and stores results.
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3
import pandas as pd
from ta.trend import SMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands


def compute_indicators(db: str = "db/market.db", ticker: str = "AAPL") -> pd.DataFrame:
    """
    Read close prices from DB, compute indicators, and store back.
    Returns a DataFrame with all indicator columns.
    """
    con = sqlite3.connect(db)
    df = pd.read_sql_query(
        "SELECT date, close FROM candles_daily WHERE ticker=? ORDER BY date",
        con, params=[ticker]
    )
    if df.empty:
        con.close()
        print(f"[INDICATORS] No candles found for {ticker}.")
        return pd.DataFrame()

    s = df["close"].astype(float)

    # ── Moving Averages ───────────────────────────────────────────────────────
    sma20  = SMAIndicator(s, window=20).sma_indicator()
    sma50  = SMAIndicator(s, window=50).sma_indicator()
    sma200 = SMAIndicator(s, window=200).sma_indicator()

    # ── RSI ───────────────────────────────────────────────────────────────────
    rsi14 = RSIIndicator(s, window=14).rsi()

    # ── MACD ──────────────────────────────────────────────────────────────────
    macd_obj   = MACD(s)
    macd       = macd_obj.macd()
    macd_sig   = macd_obj.macd_signal()
    macd_hist  = macd_obj.macd_diff()

    # ── Bollinger Bands ───────────────────────────────────────────────────────
    bb        = BollingerBands(s, window=20, window_dev=2)
    bb_upper  = bb.bollinger_hband()
    bb_mid    = bb.bollinger_mavg()
    bb_lower  = bb.bollinger_lband()

    out = pd.DataFrame({
        "date":        df["date"],
        "sma20":       sma20,
        "sma50":       sma50,
        "sma200":      sma200,
        "rsi14":       rsi14,
        "macd":        macd,
        "macd_signal": macd_sig,
        "macd_hist":   macd_hist,
        "bb_upper":    bb_upper,
        "bb_mid":      bb_mid,
        "bb_lower":    bb_lower,
    })

    # Store to DB (keep rows even with NaN so we can join on date)
    cur = con.cursor()
    for row in out.itertuples(index=False):
        cur.execute("""INSERT OR REPLACE INTO indicators_daily
            (ticker,date,sma20,sma50,sma200,rsi14,macd,macd_signal,
             macd_hist,bb_upper,bb_mid,bb_lower)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (ticker, row.date,
             _n(row.sma20), _n(row.sma50), _n(row.sma200), _n(row.rsi14),
             _n(row.macd),  _n(row.macd_signal), _n(row.macd_hist),
             _n(row.bb_upper), _n(row.bb_mid), _n(row.bb_lower)))
    con.commit()
    con.close()
    print(f"[INDICATORS] Computed & stored indicators for {ticker}.")
    return out


def _n(val):
    """Convert NaN to None for SQLite."""
    import math
    try:
        return None if math.isnan(float(val)) else float(val)
    except Exception:
        return None


def simple_signal_row(prev: dict, now: dict) -> str:
    """Return BUY / SELL / HOLD based on SMA20/50 crossover."""
    try:
        buy  = (prev["sma20"] < prev["sma50"]) and (now["sma20"] >= now["sma50"])
        sell = (prev["sma20"] > prev["sma50"]) and (now["sma20"] <= now["sma50"])
        return "BUY" if buy else "SELL" if sell else "HOLD"
    except Exception:
        return "HOLD"


def get_indicators(db: str = "db/market.db", ticker: str = "AAPL") -> pd.DataFrame:
    """Read indicator rows from SQLite."""
    con = sqlite3.connect(db)
    df = pd.read_sql_query(
        "SELECT * FROM indicators_daily WHERE ticker=? ORDER BY date",
        con, params=[ticker]
    )
    con.close()
    return df
