# data/ — CSV Fallback Files

Place CSV stock data files here when offline or when Yahoo Finance is unavailable.

## Expected Format

The CSV must have these columns (case-insensitive):

```
Date, Open, High, Low, Close, Adj Close, Volume
```

## Example (Yahoo Finance Download)

1. Go to https://finance.yahoo.com/quote/AAPL/history/
2. Click **Download** to get a CSV
3. Save it here as `AAPL.csv`

## Using CSV in Code

```python
from src.ingest import load_csv_fallback

df = load_csv_fallback("data/AAPL.csv")
```

## Sample Data Row

```
Date,Open,High,Low,Close,Adj Close,Volume
2023-01-03,130.28,130.90,124.17,125.07,124.18,112117500
```
