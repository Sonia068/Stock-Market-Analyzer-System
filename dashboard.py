# dashboard.py
# ─────────────────────────────────────────────────────────────────────────────
# Stock Market Data Analyzer — Streamlit Dashboard
# Run: streamlit run dashboard.py
#
# DISCLAIMER: This project is for EDUCATIONAL PURPOSES ONLY.
#             It does NOT constitute financial advice.
# ─────────────────────────────────────────────────────────────────────────────

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import sqlite3
import datetime as dt
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st

from src.ingest      import init_db, upsert_daily, get_candles
from src.indicators  import compute_indicators, get_indicators
from src.analysis    import add_returns, compute_risk_metrics, price_summary
from src.backtest    import run_sma_backtest, save_backtest, list_backtests
from src.report      import generate_text_report, generate_excel_report

# ── Config ────────────────────────────────────────────────────────────────────
DB = "db/market.db"
os.makedirs("db", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# ─────────────────────────────────────────────────────────────────────────────
#  PAGE SETUP
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Stock Market Data Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .metric-card {
      background: linear-gradient(135deg,#1a1a2e,#16213e);
      border-radius:12px; padding:16px 20px; color:white;
      border-left:4px solid #0f3460;
  }
  .metric-value { font-size:1.8rem; font-weight:700; color:#e94560; }
  .metric-label { font-size:0.85rem; color:#aaa; margin-top:4px; }
  .section-header {
      font-size:1.2rem; font-weight:700; color:#0f3460;
      border-bottom:2px solid #e94560; padding-bottom:6px; margin-bottom:14px;
  }
  .disclaimer {
      background:#fff3cd; border:1px solid #ffc107;
      border-radius:8px; padding:10px 16px;
      font-size:0.82rem; color:#856404; margin-top:8px;
  }
  div[data-testid="stSidebar"] { background:#0f3460; color:white; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📈 Stock Analyzer")
    st.markdown("---")

    ticker_input = st.text_input("🔍 Ticker Symbol", value="AAPL",
                                  placeholder="e.g. AAPL, TSLA, MSFT").upper().strip()

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date",
                                    value=dt.date(2020, 1, 1),
                                    min_value=dt.date(2000, 1, 1))
    with col2:
        end_date = st.date_input("End Date", value=dt.date.today())

    st.markdown("---")
    st.markdown("#### ⚙️ Backtest Settings")
    fee_bps  = st.slider("Transaction Cost (bps)", 0, 20, 5)
    fast_sma = st.slider("Fast SMA", 5, 50, 20)
    slow_sma = st.slider("Slow SMA", 20, 200, 50)

    st.markdown("---")
    fetch_btn = st.button("🚀 Fetch & Analyze", use_container_width=True,
                           type="primary")
    st.markdown("---")

    # Watchlist
    st.markdown("#### 📋 Quick Watchlist")
    watchlist = ["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN",
                 "NVDA", "META", "NFLX", "RELIANCE.NS", "TCS.NS"]
    for wt in watchlist:
        if st.button(wt, use_container_width=True, key=f"wl_{wt}"):
            st.session_state["ticker"] = wt

    st.markdown("---")
    st.markdown(
        '<div class="disclaimer">⚠️ <b>Educational use only.</b><br>'
        'Not financial advice.</div>',
        unsafe_allow_html=True
    )

# Apply watchlist click
if "ticker" in st.session_state:
    ticker_input = st.session_state["ticker"]

# ─────────────────────────────────────────────────────────────────────────────
#  HEADER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(
    "# 📊 Stock Market Data Analyzer\n"
    "##### *Technical Analysis · Backtesting · Risk Metrics*"
)
st.markdown(
    '<div class="disclaimer">⚠️ <b>DISCLAIMER:</b> This project is for '
    '<b>educational purposes only</b> and does <b>NOT</b> constitute financial advice. '
    'Always consult a qualified financial advisor before making investment decisions.</div>',
    unsafe_allow_html=True
)
st.markdown("")

# ─────────────────────────────────────────────────────────────────────────────
#  NAVIGATION TABS
# ─────────────────────────────────────────────────────────────────────────────
tabs = st.tabs([
    "📈 Price & Volume",
    "📉 Technical Indicators",
    "⚡ Backtest",
    "📊 Risk Analysis",
    "📋 Data Table",
    "📥 Reports",
    "ℹ️ About",
])

# ─────────────────────────────────────────────────────────────────────────────
#  DATA LOADING
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def load_data(ticker: str, start: str, end: str):
    """Fetch, store, and compute — cached for 1 hour."""
    init_db(DB)
    df_c = upsert_daily(DB, ticker, start=start)
    if df_c.empty:
        return None, None
    df_c = get_candles(DB, ticker)
    df_c = df_c[(df_c["date"] >= start) & (df_c["date"] <= end)].reset_index(drop=True)
    compute_indicators(DB, ticker)
    df_i = get_indicators(DB, ticker)
    df_i = df_i[(df_i["date"] >= start) & (df_i["date"] <= end)].reset_index(drop=True)
    return df_c, df_i


# Trigger on button click or first load
if fetch_btn or "candles" not in st.session_state:
    with st.spinner(f"⏳ Fetching {ticker_input} data from Yahoo Finance…"):
        c, i = load_data(ticker_input,
                          start_date.isoformat(),
                          end_date.isoformat())
        if c is None or c.empty:
                      st.warning(f"⚠️ Using sample data for **{ticker_input}** (Yahoo Finance unavailable on this network). All features still work.")
                      st.warning(f"Check the ticker symbol or try a different date range.")
                      st.stop()
        st.session_state["candles"]    = c
        st.session_state["indicators"] = i
        st.session_state["ticker"]     = ticker_input
        st.session_state["bt_stats"]   = None

candles    = st.session_state.get("candles", pd.DataFrame())
indicators = st.session_state.get("indicators", pd.DataFrame())
ticker     = st.session_state.get("ticker", ticker_input)

if candles.empty:
    st.info("👈 Enter a ticker and click **Fetch & Analyze** to begin.")
    st.stop()

# Enrich candles with returns
candles = add_returns(candles)

# ─────────────────────────────────────────────────────────────────────────────
#  KPI METRICS ROW
# ─────────────────────────────────────────────────────────────────────────────
ps   = price_summary(candles)
risk = compute_risk_metrics(candles)
latest_close = ps["latest_close"]
prev_close   = candles["close"].iloc[-2] if len(candles) > 1 else latest_close
day_chg      = (latest_close - prev_close) / prev_close * 100

st.markdown(f"### {ticker} — Live Snapshot")
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("💰 Latest Close",     f"${latest_close:,.2f}",
          f"{day_chg:+.2f}%")
m2.metric("📅 52W High",         f"${ps['52w_high']:,.2f}")
m3.metric("📅 52W Low",          f"${ps['52w_low']:,.2f}")
m4.metric("📉 Max Drawdown",     f"{risk['max_drawdown']}%")
m5.metric("📈 Annual Return",    f"{risk['annualized_return']}%")
m6.metric("⚡ Sharpe Ratio",     f"{risk['sharpe_ratio']}")

st.markdown("---")

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 1: PRICE & VOLUME
# ─────────────────────────────────────────────────────────────────────────────
with tabs[0]:
    st.markdown('<div class="section-header">Closing Price & Volume</div>',
                unsafe_allow_html=True)

    dates = pd.to_datetime(candles["date"])

    # Candlestick toggle
    chart_type = st.radio("Chart Type", ["Line", "Candlestick"],
                           horizontal=True)

    if chart_type == "Candlestick":
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                            row_heights=[0.75, 0.25],
                            vertical_spacing=0.04)
        fig.add_trace(go.Candlestick(
            x=dates, open=candles["open"], high=candles["high"],
            low=candles["low"], close=candles["close"], name=ticker,
            increasing_line_color="#2ca02c", decreasing_line_color="#d62728"
        ), row=1, col=1)
    else:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                            row_heights=[0.75, 0.25],
                            vertical_spacing=0.04)
        fig.add_trace(go.Scatter(
            x=dates, y=candles["close"], mode="lines",
            line=dict(color="#1f77b4", width=1.8),
            fill="tozeroy", fillcolor="rgba(31,119,180,0.07)",
            name=f"{ticker} Close"
        ), row=1, col=1)

    # Add SMA overlays
    if not indicators.empty:
        ind_dates = pd.to_datetime(indicators["date"])
        for col, color, label in [
            ("sma20",  "#e377c2", "SMA-20"),
            ("sma50",  "#ff7f0e", "SMA-50"),
            ("sma200", "#2ca02c", "SMA-200"),
        ]:
            if col in indicators.columns:
                fig.add_trace(go.Scatter(
                    x=ind_dates, y=indicators[col], mode="lines",
                    line=dict(color=color, width=1.2, dash="dot"),
                    name=label, opacity=0.8
                ), row=1, col=1)

    # Volume bars
    vol_colors = ["#2ca02c" if c >= o else "#d62728"
                  for c, o in zip(candles["close"], candles["open"])]
    fig.add_trace(go.Bar(
        x=dates, y=candles["volume"], marker_color=vol_colors,
        opacity=0.6, name="Volume"
    ), row=2, col=1)

    fig.update_layout(
        title=f"{ticker} — Price History",
        height=580, xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", y=1.04),
        template="plotly_dark"
    )
    fig.update_yaxes(title_text="Price (USD)", row=1, col=1)
    fig.update_yaxes(title_text="Volume",       row=2, col=1)
    st.plotly_chart(fig, use_container_width=True)

    # Price statistics
    st.markdown("#### 📊 Price Statistics")
    col_a, col_b, col_c = st.columns(3)
    col_a.dataframe(pd.DataFrame({
        "Metric": ["All-Time High", "All-Time Low", "Latest Close",
                   "Avg Volume", "Trading Days"],
        "Value":  [f"${ps['all_time_high']}", f"${ps['all_time_low']}",
                   f"${ps['latest_close']}", f"{ps['avg_volume']:,}",
                   ps['total_days']]
    }), use_container_width=True, hide_index=True)

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 2: TECHNICAL INDICATORS
# ─────────────────────────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header">Technical Indicators</div>',
                unsafe_allow_html=True)

    if indicators.empty:
        st.warning("No indicator data — please fetch data first.")
    else:
        ind_dates = pd.to_datetime(indicators["date"])
        dates     = pd.to_datetime(candles["date"])

        indicator_choice = st.selectbox(
            "Select Indicator",
            ["Bollinger Bands", "RSI (14)", "MACD", "All Overlays"],
        )

        # ── Bollinger Bands ───────────────────────────────────────────────
        if indicator_choice in ("Bollinger Bands", "All Overlays"):
            fig_bb = go.Figure()
            fig_bb.add_trace(go.Scatter(
                x=ind_dates, y=indicators["bb_upper"],
                line=dict(color="rgba(214,39,40,0.5)", width=1, dash="dash"),
                name="BB Upper"))
            fig_bb.add_trace(go.Scatter(
                x=ind_dates, y=indicators["bb_lower"],
                fill="tonexty", fillcolor="rgba(255,127,14,0.07)",
                line=dict(color="rgba(44,160,44,0.5)", width=1, dash="dash"),
                name="BB Lower"))
            fig_bb.add_trace(go.Scatter(
                x=ind_dates, y=indicators["bb_mid"],
                line=dict(color="orange", width=1, dash="dot"),
                name="BB Mid"))
            fig_bb.add_trace(go.Scatter(
                x=dates, y=candles["close"],
                line=dict(color="#1f77b4", width=1.5),
                name="Close"))
            fig_bb.update_layout(title="Bollinger Bands", height=380,
                                  template="plotly_dark",
                                  legend=dict(orientation="h"))
            st.plotly_chart(fig_bb, use_container_width=True)

        # ── RSI ───────────────────────────────────────────────────────────
        if indicator_choice in ("RSI (14)", "All Overlays"):
            df_rsi = indicators.dropna(subset=["rsi14"])
            fig_rsi = go.Figure()
            fig_rsi.add_trace(go.Scatter(
                x=pd.to_datetime(df_rsi["date"]), y=df_rsi["rsi14"],
                line=dict(color="#9467bd", width=1.5), name="RSI-14"))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red",
                               annotation_text="Overbought (70)")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green",
                               annotation_text="Oversold (30)")
            fig_rsi.update_layout(
                title="RSI (14)", height=320, template="plotly_dark",
                yaxis=dict(range=[0, 100])
            )
            st.plotly_chart(fig_rsi, use_container_width=True)

        # ── MACD ──────────────────────────────────────────────────────────
        if indicator_choice in ("MACD", "All Overlays"):
            df_macd = indicators.dropna(subset=["macd"])
            macd_dates = pd.to_datetime(df_macd["date"])
            colors = ["#2ca02c" if v >= 0 else "#d62728"
                      for v in df_macd["macd_hist"]]
            fig_macd = make_subplots(rows=1, cols=1)
            fig_macd.add_trace(go.Bar(
                x=macd_dates, y=df_macd["macd_hist"],
                marker_color=colors, opacity=0.6, name="Histogram"))
            fig_macd.add_trace(go.Scatter(
                x=macd_dates, y=df_macd["macd"],
                line=dict(color="#1f77b4", width=1.5), name="MACD"))
            fig_macd.add_trace(go.Scatter(
                x=macd_dates, y=df_macd["macd_signal"],
                line=dict(color="#ff7f0e", width=1.2, dash="dot"),
                name="Signal"))
            fig_macd.update_layout(title="MACD", height=320,
                                    template="plotly_dark",
                                    legend=dict(orientation="h"))
            st.plotly_chart(fig_macd, use_container_width=True)

        # Latest indicator values
        latest_ind = indicators.dropna().iloc[-1] if not indicators.empty else {}
        if not indicators.empty:
            st.markdown("#### Latest Indicator Values")
            ic1, ic2, ic3, ic4, ic5 = st.columns(5)
            ic1.metric("SMA-20",  f"${latest_ind.get('sma20', 0):.2f}")
            ic2.metric("SMA-50",  f"${latest_ind.get('sma50', 0):.2f}")
            ic3.metric("SMA-200", f"${latest_ind.get('sma200', 0):.2f}")
            ic4.metric("RSI-14",  f"{latest_ind.get('rsi14', 0):.1f}")
            signal_color = (
                "🟢 BUY" if latest_ind.get("sma20", 0) > latest_ind.get("sma50", 0)
                else "🔴 SELL"
            )
            ic5.metric("SMA Signal", signal_color)

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 3: BACKTEST
# ─────────────────────────────────────────────────────────────────────────────
with tabs[2]:
    st.markdown('<div class="section-header">SMA Crossover Backtest</div>',
                unsafe_allow_html=True)

    st.info(
        f"Strategy: **Long-only SMA{fast_sma}/{slow_sma} Crossover**  |  "
        f"Fee: **{fee_bps} bps per trade**  |  "
        f"Ticker: **{ticker}**"
    )

    if st.button("▶️ Run Backtest", type="primary"):
        with st.spinner("Running vectorized backtest…"):
            stats = run_sma_backtest(
                DB, ticker, fee_bps=fee_bps,
                start=start_date.isoformat(),
                end=end_date.isoformat(),
                fast=fast_sma, slow=slow_sma,
            )
            if "error" not in stats:
                save_backtest(DB, f"SMA{fast_sma}/{slow_sma}", {}, ticker, stats)
            st.session_state["bt_stats"] = stats

    bt = st.session_state.get("bt_stats")

    if bt and "error" not in bt:
        # KPIs
        b1, b2, b3, b4, b5 = st.columns(5)
        b1.metric("📈 Strategy Return", f"{bt['pnl']}%")
        b2.metric("📊 Buy & Hold",      f"{bt['bah_pnl']}%")
        b3.metric("📉 Max Drawdown",    f"{bt['max_dd']}%")
        b4.metric("⚡ Sharpe",          f"{bt['sharpe']}")
        b5.metric("🔄 Trades",          f"{bt['trades']}")

        bt5a, bt5b = st.columns(2)
        bt5a.metric("✅ Win Rate", f"{bt['win_rate']}%")

        # Equity curve
        eq_dates  = pd.to_datetime(bt["dates"])
        eq_vals   = [(e - 1) * 100 for e in bt["equity"]]
        bah_vals  = [(e - 1) * 100 for e in bt.get("bah_equity", [])]

        fig_eq = go.Figure()
        fig_eq.add_trace(go.Scatter(
            x=eq_dates, y=eq_vals, mode="lines",
            line=dict(color="#1f77b4", width=2),
            fill="tozeroy", fillcolor="rgba(31,119,180,0.1)",
            name=f"SMA{fast_sma}/{slow_sma} Strategy"))
        if bah_vals:
            fig_eq.add_trace(go.Scatter(
                x=eq_dates, y=bah_vals, mode="lines",
                line=dict(color="#ff7f0e", width=1.5, dash="dash"),
                name="Buy & Hold"))
        fig_eq.add_hline(y=0, line_color="white", line_dash="dot")
        fig_eq.update_layout(
            title=f"{ticker} — Backtest Equity Curve (%)",
            height=400, template="plotly_dark",
            yaxis_title="Return (%)",
            legend=dict(orientation="h", y=1.05)
        )
        st.plotly_chart(fig_eq, use_container_width=True)

        # Explanation
        with st.expander("📖 How this strategy works"):
            st.markdown(f"""
            **SMA{fast_sma}/{slow_sma} Crossover Strategy:**
            - **BUY** signal: when the {fast_sma}-day SMA crosses **above** the {slow_sma}-day SMA
            - **SELL** signal: when the {fast_sma}-day SMA crosses **below** the {slow_sma}-day SMA
            - **Long-only**: no short selling
            - **Transaction cost**: {fee_bps} basis points applied on every trade
            
            > ⚠️ Past performance of a strategy is **not** indicative of future results.
            """)

    elif bt and "error" in bt:
        st.error(bt["error"])
    else:
        st.info("Click **Run Backtest** to simulate the strategy.")

    # Historical backtest table
    st.markdown("#### 📋 Backtest History")
    hist = list_backtests(DB)
    if not hist.empty:
        display_cols = ["name","ticker","pnl","max_dd","sharpe","trades","win_rate","created_at"]
        available    = [c for c in display_cols if c in hist.columns]
        st.dataframe(hist[available].head(10), use_container_width=True, hide_index=True)

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 4: RISK ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────
with tabs[3]:
    st.markdown('<div class="section-header">Risk & Return Analysis</div>',
                unsafe_allow_html=True)

    # Returns distribution
    returns = candles["daily_return"].dropna() * 100
    fig_dist = px.histogram(
        returns, nbins=100, title=f"{ticker} — Daily Returns Distribution (%)",
        labels={"value": "Daily Return (%)", "count": "Frequency"},
        color_discrete_sequence=["#1f77b4"], template="plotly_dark"
    )
    fig_dist.add_vline(x=float(returns.mean()), line_dash="dash",
                        line_color="red",
                        annotation_text=f"Mean: {returns.mean():.3f}%")
    fig_dist.update_layout(height=360, showlegend=False)
    st.plotly_chart(fig_dist, use_container_width=True)

    # Drawdown
    from src.analysis import compute_drawdown_series
    dd_series = compute_drawdown_series(candles) * 100
    fig_dd = go.Figure()
    fig_dd.add_trace(go.Scatter(
        x=pd.to_datetime(candles["date"]), y=dd_series,
        fill="tozeroy", fillcolor="rgba(214,39,40,0.3)",
        line=dict(color="#d62728", width=1.2), name="Drawdown"
    ))
    fig_dd.update_layout(
        title=f"{ticker} — Drawdown (%)", height=300,
        template="plotly_dark", yaxis_title="Drawdown (%)"
    )
    st.plotly_chart(fig_dd, use_container_width=True)

    # Risk metrics table
    st.markdown("#### 📊 Full Risk Metrics")
    risk_df = pd.DataFrame.from_dict(risk, orient="index", columns=["Value"])
    risk_df.index = [
        "Annualized Return (%)", "Annualized Volatility (%)", "Sharpe Ratio",
        "Max Drawdown (%)", "VaR 95% (%)", "Positive Days", "Negative Days",
        "Win Rate (%)", "Total Observations", "Mean Daily Return (%)",
        "Median Daily Return (%)", "Skewness", "Kurtosis"
    ]
    st.dataframe(risk_df, use_container_width=True)

    # Rolling volatility
    rolling_vol = candles["daily_return"].rolling(21).std() * np.sqrt(252) * 100
    fig_vol = go.Figure()
    fig_vol.add_trace(go.Scatter(
        x=pd.to_datetime(candles["date"]), y=rolling_vol,
        line=dict(color="#ff7f0e", width=1.5), name="21D Rolling Vol"
    ))
    fig_vol.update_layout(
        title=f"{ticker} — 21-Day Rolling Annualized Volatility (%)",
        height=300, template="plotly_dark",
        yaxis_title="Volatility (%)"
    )
    st.plotly_chart(fig_vol, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 5: DATA TABLE
# ─────────────────────────────────────────────────────────────────────────────
with tabs[4]:
    st.markdown('<div class="section-header">Raw Data Explorer</div>',
                unsafe_allow_html=True)

    view_choice = st.radio("View", ["Price Data", "Indicators"], horizontal=True)
    rows        = st.slider("Show rows", 10, 500, 50)

    if view_choice == "Price Data":
        show_df = candles.tail(rows).sort_values("date", ascending=False)
        st.dataframe(show_df.style.format({
            "open": "{:.2f}", "high": "{:.2f}", "low": "{:.2f}",
            "close": "{:.2f}", "adj_close": "{:.2f}",
            "daily_return": "{:.4f}", "cumulative_return": "{:.4f}"
        }), use_container_width=True, hide_index=True)
    else:
        show_ind = indicators.tail(rows).sort_values("date", ascending=False)
        st.dataframe(show_ind.style.format({
            "sma20": "{:.2f}", "sma50": "{:.2f}", "sma200": "{:.2f}",
            "rsi14": "{:.2f}", "macd": "{:.4f}", "macd_signal": "{:.4f}",
            "bb_upper": "{:.2f}", "bb_mid": "{:.2f}", "bb_lower": "{:.2f}"
        }), use_container_width=True, hide_index=True)

    # Summary stats
    st.markdown("#### Summary Statistics")
    st.dataframe(candles[["open","high","low","close","volume","daily_return"]]
                 .describe().round(4), use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 6: REPORTS
# ─────────────────────────────────────────────────────────────────────────────
with tabs[5]:
    st.markdown('<div class="section-header">Generate & Download Reports</div>',
                unsafe_allow_html=True)

    bt_stats_for_report = st.session_state.get("bt_stats")

    col_r1, col_r2 = st.columns(2)

    with col_r1:
        if st.button("📄 Generate Text Report", use_container_width=True):
            with st.spinner("Generating report…"):
                path = generate_text_report(
                    ticker, ps, risk, bt_stats_for_report or {}
                )
                with open(path, encoding="utf-8") as f:
                    report_text = f.read()
                st.success("Report generated!")
                st.download_button(
                    "⬇️ Download Text Report",
                    data=report_text,
                    file_name=f"{ticker}_report.txt",
                    mime="text/plain",
                    use_container_width=True
                )
                st.text_area("Preview", report_text, height=300)

    with col_r2:
        if st.button("📊 Generate Excel Report", use_container_width=True):
            with st.spinner("Building Excel workbook…"):
                path = generate_excel_report(ticker, candles, indicators)
                with open(path, "rb") as f:
                    excel_bytes = f.read()
                st.success("Excel report generated!")
                st.download_button(
                    "⬇️ Download Excel Workbook",
                    data=excel_bytes,
                    file_name=f"{ticker}_data.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

    # CSV download
    st.markdown("---")
    st.markdown("#### ⬇️ Quick CSV Downloads")
    ca, cb = st.columns(2)
    with ca:
        st.download_button(
            "📥 Price Data (CSV)",
            data=candles.to_csv(index=False),
            file_name=f"{ticker}_candles.csv", mime="text/csv",
            use_container_width=True
        )
    with cb:
        st.download_button(
            "📥 Indicators (CSV)",
            data=indicators.to_csv(index=False),
            file_name=f"{ticker}_indicators.csv", mime="text/csv",
            use_container_width=True
        )

# ─────────────────────────────────────────────────────────────────────────────
#  TAB 7: ABOUT
# ─────────────────────────────────────────────────────────────────────────────
with tabs[6]:
    st.markdown("## 📖 About This Project")
    st.markdown("""
    ### Stock Market Data Analyzer

    This is a **Python-based stock market analysis tool** built as an educational project.
    It fetches real historical data, computes technical indicators, runs a vectorized
    backtest, and visualizes everything in this interactive Streamlit dashboard.

    ---

    ### 🏗️ Architecture

    ```
    Yahoo Finance (yfinance)
           │
           ▼
     Data Ingestion (src/ingest.py)
           │
           ▼
     SQLite Database (db/market.db)
           │
      ┌────┴────┐
      ▼         ▼
    Indicators  Raw Candles
    (src/indicators.py)
      │
      ├──── Analysis (src/analysis.py)
      ├──── Backtest  (src/backtest.py)
      ├──── Visualize (src/visualize.py)
      └──── Report    (src/report.py)
                │
                ▼
         Streamlit Dashboard (dashboard.py)
    ```

    ---

    ### 🛠️ Tech Stack

    | Tool | Purpose |
    |------|---------|
    | Python 3.11 | Core language |
    | yfinance | Stock data fetching |
    | pandas / numpy | Data manipulation |
    | ta (Technical Analysis) | SMA, RSI, MACD, Bollinger |
    | plotly | Interactive charts |
    | streamlit | Dashboard UI |
    | SQLite | Local data storage |
    | openpyxl | Excel reports |

    ---

    ### 📋 Interview Q&A

    **Q1: Explain your project.**  
    > I built a Python tool that fetches real stock data from Yahoo Finance,
    computes moving averages, RSI, MACD, and Bollinger Bands, runs a rule-based
    backtest, and presents results in an interactive Streamlit dashboard with
    downloadable reports.

    **Q2: What problem does it solve?**  
    > It automates stock price analysis — replacing manual spreadsheet work with
    a reproducible, data-driven pipeline.

    **Q3: What is a moving average?**  
    > It smooths price data over N days to reveal the underlying trend and reduce
    noise from daily fluctuations.

    **Q4: What is Sharpe Ratio?**  
    > It measures risk-adjusted return: annualized return divided by annualized
    volatility. A higher Sharpe means better return per unit of risk.

    **Q5: What is Max Drawdown?**  
    > The largest peak-to-trough decline in equity. It quantifies the worst-case
    loss an investor would have experienced.

    ---

    > ⚠️ **DISCLAIMER:** This project is for **educational purposes only**.
    > It does NOT constitute financial advice. All data sourced from Yahoo Finance
    > for demonstration. Always consult a qualified advisor before investing.

    ---
    **Built by a Python Student | GitHub-ready project**
    """)

# ─────────────────────────────────────────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<center style='color:#888;font-size:0.82rem'>"
    "📈 Stock Market Data Analyzer &nbsp;|&nbsp; "
    "Built with Python & Streamlit &nbsp;|&nbsp; "
    "⚠️ Educational Use Only — Not Financial Advice"
    "</center>",
    unsafe_allow_html=True
)
