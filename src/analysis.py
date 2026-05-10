# src/analysis.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Returns, Volatility & Risk Analysis Module
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import numpy as np
import pandas as pd


def add_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add daily_return and cumulative_return columns to a candles DataFrame.
    Input df must have a 'close' column sorted by date ascending.
    """
    df = df.copy()
    df["daily_return"]      = df["close"].pct_change()
    df["log_return"]        = np.log(df["close"] / df["close"].shift(1))
    df["cumulative_return"] = (1 + df["daily_return"]).cumprod() - 1
    return df


def compute_risk_metrics(df: pd.DataFrame) -> dict:
    """
    Given a DataFrame with 'daily_return' column, compute key risk metrics.
    Returns a dict of stats.
    """
    r = df["daily_return"].dropna()

    annualized_return   = float(r.mean() * 252)
    annualized_vol      = float(r.std() * np.sqrt(252))
    sharpe              = annualized_return / (annualized_vol + 1e-9)

    # Max Drawdown
    cum = (1 + r).cumprod()
    peak = cum.cummax()
    drawdown = (cum / peak) - 1
    max_dd   = float(drawdown.min())

    # Value at Risk (95 %)
    var_95 = float(np.percentile(r, 5))

    # Positive / Negative days
    pos_days = int((r > 0).sum())
    neg_days = int((r < 0).sum())
    win_rate = pos_days / len(r) if len(r) > 0 else 0

    return {
        "annualized_return":   round(annualized_return * 100, 2),   # %
        "annualized_vol":      round(annualized_vol * 100, 2),       # %
        "sharpe_ratio":        round(sharpe, 3),
        "max_drawdown":        round(max_dd * 100, 2),               # %
        "var_95":              round(var_95 * 100, 2),               # %
        "positive_days":       pos_days,
        "negative_days":       neg_days,
        "win_rate":            round(win_rate * 100, 2),             # %
        "total_observations":  len(r),
        "mean_daily_return":   round(float(r.mean()) * 100, 4),     # %
        "median_daily_return": round(float(r.median()) * 100, 4),   # %
        "skewness":            round(float(r.skew()), 4),
        "kurtosis":            round(float(r.kurtosis()), 4),
    }


def compute_drawdown_series(df: pd.DataFrame) -> pd.Series:
    """Return a Series of drawdown values for each date."""
    r   = df["daily_return"].fillna(0)
    cum = (1 + r).cumprod()
    peak = cum.cummax()
    return (cum / peak) - 1


def price_summary(df: pd.DataFrame) -> dict:
    """High-level price summary stats."""
    return {
        "latest_close":  round(df["close"].iloc[-1], 2),
        "52w_high":      round(df["close"].tail(252).max(), 2),
        "52w_low":       round(df["close"].tail(252).min(), 2),
        "all_time_high": round(df["close"].max(), 2),
        "all_time_low":  round(df["close"].min(), 2),
        "avg_volume":    int(df["volume"].mean()),
        "start_date":    df["date"].iloc[0],
        "end_date":      df["date"].iloc[-1],
        "total_days":    len(df),
    }
