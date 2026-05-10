# src/ingest.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Data Ingestion Module
# Fetches OHLCV data from Yahoo Finance and stores in SQLite.
# DISCLAIMER: This project is for educational purposes only.
#             It is NOT financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import sqlite3
import datetime as dt
import os

import pandas as pd
import yfinance as yf


def init_db(db: str = "db/market.db") -> None:
    """Create all required tables if they don't already exist."""
    os.makedirs(os.path.dirname(db), exist_ok=True)
    con = sqlite3.connect(db)
    cur = con.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS symbols (
            ticker   TEXT PRIMARY KEY,
            name     TEXT,
            exchange TEXT,
            currency TEXT
        );

        CREATE TABLE IF NOT EXISTS candles_daily (
            ticker    TEXT,
            date      TEXT,
            open      REAL,
            high      REAL,
            low       REAL,
            close     REAL,
            adj_close REAL,
            volume    INTEGER,
            PRIMARY KEY (ticker, date)
        );

        CREATE TABLE IF NOT EXISTS indicators_daily (
            ticker      TEXT,
            date        TEXT,
            sma20       REAL,
            sma50       REAL,
            sma200      REAL,
            rsi14       REAL,
            macd        REAL,
            macd_signal REAL,
            macd_hist   REAL,
            bb_upper    REAL,
            bb_mid      REAL,
            bb_lower    REAL,
            PRIMARY KEY (ticker, date)
        );

        CREATE TABLE IF NOT EXISTS backtests (
            id         TEXT PRIMARY KEY,
            name       TEXT,
            params_json TEXT,
            start      TEXT,
            end        TEXT,
            ticker     TEXT,
            pnl        REAL,
            max_dd     REAL,
            sharpe     REAL,
            trades     INT,
            win_rate   REAL,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS portfolio_tx (
            id     TEXT PRIMARY KEY,
            ticker TEXT,
            ts     TEXT,
            side   TEXT,
            qty    REAL,
            price  REAL,
            fees   REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id         TEXT PRIMARY KEY,
            ticker     TEXT,
            rule       TEXT,
            threshold  REAL,
            active     INT DEFAULT 1,
            last_fired TEXT
        );
    """)
    con.commit()
    con.close()
    print(f"[DB] Initialized: {db}")


def fetch_daily(ticker: str, start: str = "2018-01-01", end: str = None) -> pd.DataFrame:
    end = end or dt.date.today().isoformat()
    print(f"[INGEST] Downloading {ticker}  {start} → {end}")
    try:
        import yfinance as yf
        yf.set_tz_cache_location("cache")
        raw = yf.download(ticker, start=start, end=end,
                          auto_adjust=False, progress=False,
                          timeout=15, threads=False)
        if raw.empty:
            raise ValueError(f"No data returned for {ticker}")
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = [col[0] for col in raw.columns]
        raw = raw.rename(columns=str.lower).reset_index()
        raw.columns = [c.replace(" ", "_") for c in raw.columns]
        raw["date"] = pd.to_datetime(raw["date"]).dt.date.astype(str)
        if "adj_close" not in raw.columns:
            raw["adj_close"] = raw["close"]
        df = raw[["date","open","high","low","close","adj_close","volume"]].copy()
        df = df.dropna(subset=["close"])
        print(f"[INGEST] {ticker}: {len(df)} rows fetched.")
        return df
    except Exception as e:
        print(f"[INGEST] Yahoo Finance failed ({e}). Using generated sample data.")
        return _generate_sample_data(ticker, start, end)

import numpy as np
def _generate_sample_data(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Generate realistic sample OHLCV data when Yahoo Finance is unavailable."""
    import hashlib
    seed = int(hashlib.md5(ticker.encode()).hexdigest()[:8], 16) % 10000
    np.random.seed(seed)
    dates = pd.bdate_range(start=start, end=end)
    n = len(dates)
    base = {"AAPL":170,"TSLA":200,"MSFT":380,"GOOGL":160,
            "AMZN":180,"NVDA":700,"META":480,"NFLX":550}.get(ticker, 100)
    close = base * np.cumprod(1 + np.random.normal(0.0004, 0.018, n))
    open_ = close * (1 + np.random.uniform(-0.005, 0.005, n))
    high  = np.maximum(close, open_) * (1 + np.random.uniform(0, 0.012, n))
    low   = np.minimum(close, open_) * (1 - np.random.uniform(0, 0.012, n))
    vol   = np.random.randint(40_000_000, 120_000_000, n).astype(float)
    df = pd.DataFrame({
        "date":      [d.date().isoformat() for d in dates],
        "open":      open_, "high": high, "low": low,
        "close":     close, "adj_close": close, "volume": vol
    })
    print(f"[SAMPLE DATA] Generated {len(df)} rows for {ticker} (Yahoo Finance unavailable)")
    return df

def load_csv_fallback(path: str) -> pd.DataFrame:
    """
    Load OHLCV data from a local CSV file (fallback when offline).
    Expected columns: Date, Open, High, Low, Close, Adj Close, Volume
    """
    df = pd.read_csv(path, parse_dates=["Date"])
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    df["date"] = pd.to_datetime(df["date"]).dt.date.astype(str)
    if "adj_close" not in df.columns and "adj close" in df.columns:
        df.rename(columns={"adj close": "adj_close"}, inplace=True)
    if "adj_close" not in df.columns:
        df["adj_close"] = df["close"]
    df = df[["date", "open", "high", "low", "close", "adj_close", "volume"]].dropna(subset=["close"])
    print(f"[INGEST] CSV loaded: {len(df)} rows from {path}")
    return df


def upsert_daily(db: str = "db/market.db", ticker: str = "AAPL",
                 start: str = "2018-01-01") -> pd.DataFrame:
    """Fetch and upsert daily candles into SQLite. Returns the DataFrame."""
    df = fetch_daily(ticker, start=start)
    if df.empty:
        print(f"[INGEST] No data to upsert for {ticker}.")
        return df
    con = sqlite3.connect(db)
    cur = con.cursor()
    # Register ticker in symbols table
    cur.execute("INSERT OR IGNORE INTO symbols(ticker) VALUES(?)", (ticker,))
    cur.executemany(
        """INSERT OR REPLACE INTO candles_daily
           (ticker,date,open,high,low,close,adj_close,volume)
           VALUES (?,?,?,?,?,?,?,?)""",
        [(ticker, *r) for r in df.itertuples(index=False, name=None)]
    )
    con.commit()
    con.close()
    print(f"[DB] Upserted {len(df)} rows for {ticker}.")
    return df


def get_candles(db: str = "db/market.db", ticker: str = "AAPL") -> pd.DataFrame:
    """Read candles from SQLite into a DataFrame."""
    con = sqlite3.connect(db)
    df = pd.read_sql_query(
        "SELECT * FROM candles_daily WHERE ticker=? ORDER BY date",
        con, params=[ticker]
    )
    con.close()
    return df
