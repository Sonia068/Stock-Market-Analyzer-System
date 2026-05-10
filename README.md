# Stock Market Data Analyzer

## Project Overview

A complete, industry-oriented Python system that ingests historical market data from Yahoo Finance, computes technical indicators (SMA, RSI, MACD, Bollinger Bands), runs a vectorized backtest, and visualizes everything in an interactive **Streamlit dashboard** — all with zero paid APIs.

Built as a proof-of-work GitHub project demonstrating skills relevant to **Python Developer**, **Data Analyst**, **Financial Analyst**, **Business Analyst**, and **FinTech** roles.

---

## Problem Statement

Manual stock tracking in spreadsheets is slow, error-prone, and doesn't scale. This tool automates the entire pipeline:

```
Yahoo Finance
     │
     ▼
Data Ingestion (yfinance) → SQLite Storage
     │
     ├── Technical Indicators (SMA / RSI / MACD / Bollinger)
     ├── Returns & Risk Analysis (Sharpe / VaR / Drawdown)
     ├── Vectorized Backtest (SMA Crossover Strategy)
     └── Streamlit Dashboard + Reports
```

---

## Industry Relevance

| Domain               | How This Maps                                        |
| -------------------- | ---------------------------------------------------- |
| Data Engineering     | Ingest pipeline, normalized SQLite schema            |
| Data Analysis        | Time-series feature engineering, statistical metrics |
| Quantitative Finance | Vectorized backtest, Sharpe, Max Drawdown, VaR       |
| FinTech Development  | FastAPI-ready modular code, reproducible results     |
| Data Visualization   | Plotly interactive charts, Streamlit UI              |

---

## Features

- **Live Data Fetching** — Yahoo Finance via `yfinance` (free, no API key needed)
- **CSV Fallback** — works offline with local CSV files
- **SQLite Storage** — normalized OHLCV + indicator tables
- **Technical Indicators** — SMA-20/50/200, RSI-14, MACD, Bollinger Bands
- **Risk Metrics** — Sharpe Ratio, Max Drawdown, VaR 95%, Volatility
- **Vectorized Backtest** — SMA crossover with transaction costs
- **Interactive Dashboard** — 7-tab Streamlit app with Plotly charts
- **Export** — Text report, Excel workbook, CSV downloads
- **Modular Architecture** — swap data providers without refactoring

---

## Tech Stack

| Tool                        | Purpose                   |
| --------------------------- | ------------------------- |
| Python 3.11                 | Core language             |
| yfinance 0.2                | Stock data fetching       |
| pandas / numpy              | Data manipulation & math  |
| ta (technical-analysis-lib) | SMA, RSI, MACD, Bollinger |
| plotly                      | Interactive charts        |
| streamlit                   | Dashboard UI              |
| SQLite                      | Local data storage        |
| matplotlib / seaborn        | Static chart exports      |
| openpyxl                    | Excel report generation   |

---

## Folder Structure

```
Stock-Market-Data-Analyzer/
│
├── data/               # Raw CSV files (fallback data)
├── notebooks/          # Jupyter exploration notebooks
├── src/                # Core Python modules
│   ├── __init__.py
│   ├── ingest.py       # Data fetching & SQLite upsert
│   ├── indicators.py   # Technical indicator computation
│   ├── analysis.py     # Returns, volatility, risk metrics
│   ├── backtest.py     # Vectorized SMA crossover backtest
│   ├── visualize.py    # Matplotlib/Seaborn chart generation
│   └── report.py       # Text & Excel report generation
├── outputs/            # Generated charts (PNG)
├── images/             # Screenshots for README
├── reports/            # Generated TXT & XLSX reports
├── docs/               # Additional documentation
├── db/                 # SQLite database (auto-created)
├── dashboard.py        # Streamlit dashboard (main UI)
├── main.py             # CLI pipeline runner
├── requirements.txt    # Python dependencies
├── .gitignore
└── README.md
```

## Screenshots

### Bollinger Bands Analysis

![Bollinger Bands](outputs/AAPL_bollinger.png)

### Drawdown Analysis

![Drawdown Analysis](outputs/AAPL_drawdown.png)

### Equity Curve

![Equity Curve](outputs/AAPL_equity_curve.png)

### MACD Indicator

![MACD Indicator](outputs/AAPL_macd.png)

### Moving Averages Analysis

![Moving Averages](outputs/AAPL_moving_averages.png)

### Price & Volume Analysis

![Price Volume](outputs/AAPL_price_volume.png)

### Returns Distribution

![Returns Distribution](outputs/AAPL_returns_dist.png)

### RSI Indicator

![RSI Indicator](outputs/AAPL_rsi.png)

### Final Analysis Report

![Report Preview](reports/AAPL_report.txt)

---

## 🎥 Demo Video

[![Watch Demo](https://img.youtube.com/vi/TBhK-srxwBg/0.jpg)](https://youtu.be/TBhK-srxwBg)

👉 **Click the image above to watch the full demo**

---

## ⚙️ Installation

### Prerequisites

- Python 3.10+ installed
- pip or conda

### 1. Clone the Repository

```bash
cd Stock-Market-Data-Analyzer
```

### 2. Create Virtual Environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## How to Run

### Option A — Streamlit Dashboard (Recommended)

```bash
streamlit run dashboard.py
```

Then open `http://localhost:8501` in your browser.

### Option B — CLI Pipeline

```bash
# Run full pipeline for AAPL
python main.py

# Custom ticker and date range
python main.py --ticker TSLA --start 2021-01-01

# Indian stocks (NSE)
python main.py --ticker RELIANCE.NS
```

---

## Expected Output

### Terminal Output

```
============================================================
  STOCK MARKET DATA ANALYZER
  Ticker: AAPL  |  2020-01-01 → 2024-12-31
============================================================
[1/7] Fetching stock data…
      1259 trading days loaded.
[2/7] Computing technical indicators…
[3/7] Calculating returns and risk metrics…

  Latest Close  : $189.30
  Annual Return : 24.5%
  Volatility    : 28.3%
  Sharpe Ratio  : 0.865
  Max Drawdown  : -31.2%

[4/7] Generating charts…
[5/7] Running backtest (SMA20/50 crossover)…
[6/7] Generating reports…
[7/7]  All done!
```

| Dashboard Tab        | Description                              |
| -------------------- | ---------------------------------------- |
| Price & Volume       | Candlestick + SMA overlays + Volume bars |
| Technical Indicators | RSI, MACD, Bollinger Bands               |
| Backtest             | Equity curve vs Buy-and-Hold             |
| Risk Analysis        | Drawdown, volatility, distribution       |

---

## Learning Outcomes

After completing this project, you will understand:

- How to fetch and clean financial time-series data
- How to compute and interpret technical indicators
- What Sharpe Ratio, Max Drawdown, and VaR mean
- How a simple algorithmic trading strategy works
- How to build interactive dashboards with Streamlit
- How to structure a Python project for GitHub

---

> **DISCLAIMER:** This project is for **educational purposes only**. Data sourced from Yahoo Finance. This is NOT financial advice. Do not make real investment decisions based on this tool.

---

_using Python · Streamlit · Plotly · yfinance_
