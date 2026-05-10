# src/visualize.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Visualization Module
# Generates and saves charts using Matplotlib / Seaborn / Plotly.
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns

CHART_DIR = "outputs"
os.makedirs(CHART_DIR, exist_ok=True)

STYLE = "seaborn-v0_8-darkgrid"
try:
    plt.style.use(STYLE)
except Exception:
    plt.style.use("ggplot")


# ── Helper ────────────────────────────────────────────────────────────────────
def _dates(df: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(df["date"])


def _save(fig, name: str) -> str:
    path = os.path.join(CHART_DIR, name)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"[CHART] Saved → {path}")
    return path


# ── 1. Closing Price + Volume ─────────────────────────────────────────────────
def plot_price_volume(df: pd.DataFrame, ticker: str) -> str:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7),
                                   gridspec_kw={"height_ratios": [3, 1]},
                                   sharex=True)
    dates = _dates(df)
    ax1.plot(dates, df["close"], color="#1f77b4", linewidth=1.5, label="Close")
    ax1.fill_between(dates, df["close"], alpha=0.08, color="#1f77b4")
    ax1.set_title(f"{ticker} — Closing Price", fontsize=14, fontweight="bold")
    ax1.set_ylabel("Price (USD)")
    ax1.legend()

    ax2.bar(dates, df["volume"], color="#aec7e8", alpha=0.8, label="Volume")
    ax2.set_ylabel("Volume")
    ax2.set_xlabel("Date")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    return _save(fig, f"{ticker}_price_volume.png")


# ── 2. Moving Averages ────────────────────────────────────────────────────────
def plot_moving_averages(candles: pd.DataFrame,
                         indicators: pd.DataFrame, ticker: str) -> str:
    merged = candles.merge(indicators[["date","sma20","sma50","sma200"]],
                           on="date", how="left")
    dates  = _dates(merged)
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.plot(dates, merged["close"], color="#444", linewidth=1,
            alpha=0.7, label="Close")
    ax.plot(dates, merged["sma20"],  color="#e377c2", linewidth=1.5,
            label="SMA-20")
    ax.plot(dates, merged["sma50"],  color="#ff7f0e", linewidth=1.5,
            label="SMA-50")
    ax.plot(dates, merged["sma200"], color="#2ca02c", linewidth=1.5,
            label="SMA-200")
    ax.set_title(f"{ticker} — Moving Averages", fontsize=14, fontweight="bold")
    ax.set_ylabel("Price (USD)")
    ax.set_xlabel("Date")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_moving_averages.png")


# ── 3. Bollinger Bands ────────────────────────────────────────────────────────
def plot_bollinger(candles: pd.DataFrame,
                   indicators: pd.DataFrame, ticker: str) -> str:
    merged = candles.merge(
        indicators[["date","bb_upper","bb_mid","bb_lower"]], on="date", how="left"
    ).dropna(subset=["bb_upper"])
    dates  = _dates(merged)
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.plot(dates, merged["close"],    color="#1f77b4", linewidth=1.2, label="Close")
    ax.plot(dates, merged["bb_upper"], color="#d62728", linewidth=0.9,
            linestyle="--", label="BB Upper")
    ax.plot(dates, merged["bb_mid"],   color="#ff7f0e", linewidth=0.9,
            linestyle="--", label="BB Mid")
    ax.plot(dates, merged["bb_lower"], color="#2ca02c", linewidth=0.9,
            linestyle="--", label="BB Lower")
    ax.fill_between(dates, merged["bb_upper"], merged["bb_lower"],
                    alpha=0.06, color="orange")
    ax.set_title(f"{ticker} — Bollinger Bands", fontsize=14, fontweight="bold")
    ax.set_ylabel("Price (USD)")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_bollinger.png")


# ── 4. RSI ────────────────────────────────────────────────────────────────────
def plot_rsi(indicators: pd.DataFrame, ticker: str) -> str:
    df = indicators.dropna(subset=["rsi14"])
    dates = _dates(df)
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(dates, df["rsi14"], color="#9467bd", linewidth=1.2, label="RSI-14")
    ax.axhline(70, color="#d62728", linewidth=1, linestyle="--", label="Overbought (70)")
    ax.axhline(30, color="#2ca02c", linewidth=1, linestyle="--", label="Oversold (30)")
    ax.fill_between(dates, df["rsi14"], 70,
                    where=df["rsi14"] >= 70, alpha=0.2, color="red")
    ax.fill_between(dates, df["rsi14"], 30,
                    where=df["rsi14"] <= 30, alpha=0.2, color="green")
    ax.set_ylim(0, 100)
    ax.set_title(f"{ticker} — RSI (14)", fontsize=14, fontweight="bold")
    ax.set_ylabel("RSI")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_rsi.png")


# ── 5. MACD ───────────────────────────────────────────────────────────────────
def plot_macd(indicators: pd.DataFrame, ticker: str) -> str:
    df    = indicators.dropna(subset=["macd"])
    dates = _dates(df)
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(dates, df["macd"],        color="#1f77b4", linewidth=1.2, label="MACD")
    ax.plot(dates, df["macd_signal"], color="#ff7f0e", linewidth=1.2, label="Signal")
    colors = ["#2ca02c" if v >= 0 else "#d62728" for v in df["macd_hist"]]
    ax.bar(dates, df["macd_hist"], color=colors, alpha=0.5, label="Histogram")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title(f"{ticker} — MACD", fontsize=14, fontweight="bold")
    ax.set_ylabel("MACD")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_macd.png")


# ── 6. Daily Returns Distribution ────────────────────────────────────────────
def plot_returns_distribution(df: pd.DataFrame, ticker: str) -> str:
    returns = df["daily_return"].dropna() * 100
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(returns, bins=80, kde=True, color="#1f77b4",
                 edgecolor="white", ax=ax)
    ax.axvline(returns.mean(), color="red",    linewidth=1.5,
               linestyle="--", label=f"Mean: {returns.mean():.2f}%")
    ax.axvline(returns.median(), color="green", linewidth=1.5,
               linestyle="--", label=f"Median: {returns.median():.2f}%")
    ax.set_title(f"{ticker} — Daily Returns Distribution",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("Daily Return (%)")
    ax.set_ylabel("Frequency")
    ax.legend()
    return _save(fig, f"{ticker}_returns_dist.png")


# ── 7. Drawdown ───────────────────────────────────────────────────────────────
def plot_drawdown(df: pd.DataFrame, ticker: str) -> str:
    from src.analysis import compute_drawdown_series
    dd    = compute_drawdown_series(df) * 100
    dates = _dates(df)
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.fill_between(dates, dd, 0, alpha=0.5, color="#d62728")
    ax.plot(dates, dd, color="#d62728", linewidth=0.8)
    ax.set_title(f"{ticker} — Drawdown (%)", fontsize=14, fontweight="bold")
    ax.set_ylabel("Drawdown (%)")
    ax.set_xlabel("Date")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_drawdown.png")


# ── 8. Backtest Equity Curve ──────────────────────────────────────────────────
def plot_equity_curve(stats: dict, ticker: str) -> str:
    dates  = pd.to_datetime(stats["dates"])
    equity = [e * 100 - 100 for e in stats["equity"]]
    bah    = [e * 100 - 100 for e in stats.get("bah_equity", [])]
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(dates, equity, color="#1f77b4", linewidth=1.5,
            label="SMA Strategy")
    if bah:
        ax.plot(dates, bah, color="#ff7f0e", linewidth=1.2,
                linestyle="--", label="Buy & Hold")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title(f"{ticker} — Backtest Equity Curve (%)",
                 fontsize=14, fontweight="bold")
    ax.set_ylabel("Return (%)")
    ax.set_xlabel("Date")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    return _save(fig, f"{ticker}_equity_curve.png")
