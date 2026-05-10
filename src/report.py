# src/report.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Report Generation Module
# Generates a text summary and Excel report.
# DISCLAIMER: For educational purposes only. Not financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import os
import datetime as dt
import pandas as pd

REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)


def generate_text_report(ticker: str, price_summary: dict,
                         risk_metrics: dict, bt_stats: dict = None) -> str:
    """Generate and save a plain-text analysis report."""
    lines = [
        "=" * 65,
        f"  STOCK MARKET DATA ANALYZER — {ticker}",
        f"  Report Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 65,
        "",
        "⚠️  DISCLAIMER: This report is for EDUCATIONAL PURPOSES ONLY.",
        "   It does NOT constitute financial advice.",
        "",
        "─" * 65,
        "  PRICE SUMMARY",
        "─" * 65,
        f"  Latest Close  : ${price_summary.get('latest_close', 'N/A')}",
        f"  52-Week High  : ${price_summary.get('52w_high', 'N/A')}",
        f"  52-Week Low   : ${price_summary.get('52w_low', 'N/A')}",
        f"  All-Time High : ${price_summary.get('all_time_high', 'N/A')}",
        f"  All-Time Low  : ${price_summary.get('all_time_low', 'N/A')}",
        f"  Avg Volume    : {price_summary.get('avg_volume', 'N/A'):,}",
        f"  Data Range    : {price_summary.get('start_date')} → {price_summary.get('end_date')}",
        f"  Trading Days  : {price_summary.get('total_days')}",
        "",
        "─" * 65,
        "  RISK & RETURN METRICS",
        "─" * 65,
        f"  Annualized Return   : {risk_metrics.get('annualized_return')}%",
        f"  Annualized Volatility: {risk_metrics.get('annualized_vol')}%",
        f"  Sharpe Ratio        : {risk_metrics.get('sharpe_ratio')}",
        f"  Max Drawdown        : {risk_metrics.get('max_drawdown')}%",
        f"  Value at Risk (95%) : {risk_metrics.get('var_95')}%",
        f"  Win Rate (days)     : {risk_metrics.get('win_rate')}%",
        f"  Positive Days       : {risk_metrics.get('positive_days')}",
        f"  Negative Days       : {risk_metrics.get('negative_days')}",
        f"  Mean Daily Return   : {risk_metrics.get('mean_daily_return')}%",
        f"  Skewness            : {risk_metrics.get('skewness')}",
        f"  Kurtosis            : {risk_metrics.get('kurtosis')}",
    ]

    if bt_stats and "pnl" in bt_stats:
        lines += [
            "",
            "─" * 65,
            "  BACKTEST RESULTS (SMA20/50 Crossover, Long-Only)",
            "─" * 65,
            f"  Strategy Return : {bt_stats.get('pnl')}%",
            f"  Buy & Hold      : {bt_stats.get('bah_pnl')}%",
            f"  Max Drawdown    : {bt_stats.get('max_dd')}%",
            f"  Sharpe Ratio    : {bt_stats.get('sharpe')}",
            f"  Total Trades    : {bt_stats.get('trades')}",
            f"  Win Rate        : {bt_stats.get('win_rate')}%",
        ]

    lines += [
        "",
        "─" * 65,
        "  GENERATED OUTPUTS",
        "─" * 65,
        "   Price & Volume Chart",
        "   Moving Averages Chart",
        "   Bollinger Bands Chart",
        "   RSI Chart",
        "   MACD Chart",
        "   Returns Distribution",
        "   Drawdown Chart",
        "   Equity Curve (if backtest run)",
        "",
        "=" * 65,
        "  Built with Python | yfinance | Pandas | Streamlit",
        "  NOT FINANCIAL ADVICE — Educational Project Only",
        "=" * 65,
    ]

    report_text = "\n".join(lines)
    path = os.path.join(REPORT_DIR, f"{ticker}_report.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(report_text)
    print(f"[REPORT] Text report saved → {path}")
    return path


def generate_excel_report(ticker: str, candles: pd.DataFrame,
                          indicators: pd.DataFrame) -> str:
    """Save candles + indicators to an Excel workbook with two sheets."""
    path = os.path.join(REPORT_DIR, f"{ticker}_data.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        candles.to_excel(writer, sheet_name="Candles", index=False)
        indicators.to_excel(writer, sheet_name="Indicators", index=False)
    print(f"[REPORT] Excel report saved → {path}")
    return path
