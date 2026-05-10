#!/usr/bin/env python3
# main.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — CLI Entry Point
# Runs the full pipeline: ingest → indicators → analysis → charts → report
#
# Usage:
#   python main.py                         # AAPL, last 3 years, with backtest
#   python main.py --ticker TSLA           # different ticker
#   python main.py --ticker MSFT --start 2019-01-01 --backtest
#
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import argparse
import os
import datetime as dt

# ── imports after path setup ──────────────────────────────────────────────────
from src.ingest     import init_db, upsert_daily, get_candles
from src.indicators import compute_indicators, get_indicators
from src.analysis   import add_returns, compute_risk_metrics, price_summary
from src.backtest   import run_sma_backtest, save_backtest
from src.visualize  import (plot_price_volume, plot_moving_averages,
                             plot_bollinger, plot_rsi, plot_macd,
                             plot_returns_distribution, plot_drawdown,
                             plot_equity_curve)
from src.report     import generate_text_report, generate_excel_report

DB = "db/market.db"


def run_pipeline(ticker: str, start: str, end: str, run_bt: bool = True):
    print("=" * 60)
    print(f"  STOCK MARKET DATA ANALYZER")
    print(f"  Ticker: {ticker}  |  {start} → {end}")
    print("=" * 60)
    print("⚠️  DISCLAIMER: Educational purposes only. Not financial advice.")
    print()

    # 1. Init DB
    init_db(DB)

    # 2. Fetch & store data
    print("[1/7] Fetching stock data…")
    upsert_daily(DB, ticker, start=start)
    candles = get_candles(DB, ticker)
    if candles.empty:
        print(f"ERROR: No data for {ticker}. Check ticker or internet connection.")
        return
    candles = candles[(candles["date"] >= start) & (candles["date"] <= end)]
    print(f"      {len(candles)} trading days loaded.")

    # 3. Compute indicators
    print("[2/7] Computing technical indicators…")
    compute_indicators(DB, ticker)
    indicators = get_indicators(DB, ticker)
    indicators = indicators[(indicators["date"] >= start) & (indicators["date"] <= end)]

    # 4. Returns & risk
    print("[3/7] Calculating returns and risk metrics…")
    candles = add_returns(candles)
    ps   = price_summary(candles)
    risk = compute_risk_metrics(candles)

    print(f"\n  Latest Close  : ${ps['latest_close']}")
    print(f"  52W High/Low  : ${ps['52w_high']} / ${ps['52w_low']}")
    print(f"  Annual Return : {risk['annualized_return']}%")
    print(f"  Volatility    : {risk['annualized_vol']}%")
    print(f"  Sharpe Ratio  : {risk['sharpe_ratio']}")
    print(f"  Max Drawdown  : {risk['max_drawdown']}%\n")

    # 5. Charts
    print("[4/7] Generating charts…")
    plot_price_volume(candles, ticker)
    plot_moving_averages(candles, indicators, ticker)
    plot_bollinger(candles, indicators, ticker)
    plot_rsi(indicators, ticker)
    plot_macd(indicators, ticker)
    plot_returns_distribution(candles, ticker)
    plot_drawdown(candles, ticker)

    # 6. Backtest
    bt_stats = {}
    if run_bt:
        print("[5/7] Running backtest (SMA20/50 crossover)…")
        bt_stats = run_sma_backtest(DB, ticker, fee_bps=5,
                                    start=start, end=end)
        if "error" not in bt_stats:
            save_backtest(DB, "SMA20/50", {}, ticker, bt_stats)
            plot_equity_curve(bt_stats, ticker)
            print(f"      Strategy return : {bt_stats['pnl']}%")
            print(f"      Buy & Hold      : {bt_stats['bah_pnl']}%")
            print(f"      Sharpe          : {bt_stats['sharpe']}")
            print(f"      Max Drawdown    : {bt_stats['max_dd']}%")
            print(f"      Trades          : {bt_stats['trades']}")
        else:
            print(f"      Backtest skipped: {bt_stats['error']}")

    # 7. Reports
    print("[6/7] Generating reports…")
    generate_text_report(ticker, ps, risk, bt_stats)
    generate_excel_report(ticker, candles, indicators)

    print("\n[7/7]  All done!")
    print(f"\n  Charts   → outputs/")
    print(f"  Reports  → reports/")
    print(f"  Database → {DB}")
    print("\n  Run Streamlit dashboard:")
    print("  streamlit run dashboard.py")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Stock Market Data Analyzer — CLI Pipeline",
        epilog="DISCLAIMER: Educational use only. Not financial advice."
    )
    parser.add_argument("--ticker",  default="AAPL",
                        help="Stock ticker symbol (default: AAPL)")
    parser.add_argument("--start",   default="2020-01-01",
                        help="Start date YYYY-MM-DD (default: 2020-01-01)")
    parser.add_argument("--end",     default=dt.date.today().isoformat(),
                        help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--backtest", action="store_true", default=True,
                        help="Run SMA crossover backtest (default: True)")
    parser.add_argument("--no-backtest", dest="backtest", action="store_false")
    args = parser.parse_args()

    run_pipeline(args.ticker, args.start, args.end, args.backtest)


if __name__ == "__main__":
    main()
