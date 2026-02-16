# xbbg Reference Guide

> Source: https://xbbg.readthedocs.io/en/stable/ and https://github.com/alpha-xone/xbbg
> xbbg version: 0.7.7 | Requires: blpapi, numpy, pandas, ruamel.yaml, pyarrow

---

## Installation

```bash
pip install xbbg
pip install blpapi --index-url=https://bcms.bloomberg.com/pip/simple/
```

Also need Bloomberg C++ SDK 3.12.1+ with DLLs in `blp/DAPI`.

---

## Quick Import

```python
from xbbg import blp
```

---

## Core Functions

### `blp.bdp()` — Reference Data (BDP)

Get current/static data for securities.

```python
blp.bdp(
    tickers='AAPL US Equity',                              # str or list
    flds=['Security_Name', 'PX_LAST', 'GICS_Sector_Name'], # str or list
    **overrides                                             # keyword overrides
)
```

**With overrides:**
```python
blp.bdp('AAPL US Equity', 'Eqy_Weighted_Avg_Px', VWAP_Dt='20240115')
```

**Returns:** DataFrame, index = tickers, columns = fields (lowercased).

---

### `blp.bdh()` — Historical Data (BDH)

Get end-of-day historical time series.

```python
blp.bdh(
    tickers='SPX Index',                       # str or list
    flds=['High', 'Low', 'Last_Price'],        # str or list
    start_date='2024-01-01',                   # str YYYY-MM-DD or YYYYMMDD
    end_date='2024-03-31',                     # str
    Per='D',                                   # Periodicity: D, W, M, Q, S, Y
    Fill='P',                                  # Fill method: P (previous), NA
    Days='T',                                  # Day count: T (trading), A (all), W (weekdays)
    CshAdjNormal=True,                         # Adjust for normal dividends
    CshAdjAbnormal=True,                       # Adjust for abnormal dividends
    CapChg=True,                               # Adjust for splits
    adjust='all',                              # Shorthand: 'all' or '-' (none)
    currency='USD',                            # Override currency
    timeout=500,                               # Timeout in ms
)
```

**Periodicity values:** `D` (daily), `W` (weekly), `M` (monthly), `Q` (quarterly), `S` (semi-annual), `Y` (yearly)

**Returns:** DataFrame with MultiIndex columns (ticker, field), DatetimeIndex.

---

### `blp.bds()` — Bulk Data (BDS)

Get bulk/array data (dividend history, index members, etc.).

```python
blp.bds(
    tickers='AAPL US Equity',
    flds='DVD_Hist_All',
    DVD_Start_Dt='20230101',
    DVD_End_Dt='20241231',
)
```

**Common bulk fields:**
| Field | Description |
|---|---|
| `DVD_Hist_All` | Full dividend history |
| `INDX_MEMBERS` | Index constituents |
| `ERN_ANN_DT_AND_PER` | Earnings dates |
| `BEST_ANALYST_RECS_BULK` | Analyst recommendations |
| `TOP_20_HOLDERS_PUBLIC_FILINGS` | Top holders |

**Returns:** DataFrame with bulk data columns.

---

### `blp.bdib()` — Intraday Bars (BDIB)

Get intraday OHLCV bars.

```python
blp.bdib(
    ticker='AAPL US Equity',
    dt='2024-01-15',                # Date string
    session='',                     # '' (full day), 'am_open_30', etc.
    ref='',                         # Reference exchange (e.g. 'ES1 Index', 'CME')
    typ='TRADE',                    # TRADE, BID, ASK
    timeout=500,                    # Timeout in ms
)
```

**Sessions:** `''` (full), `am_open_30`, `am_close_30`, `pm_open_30`, `pm_close_30`, etc.

**Returns:** DataFrame with time index, columns: open, high, low, close, volume, num_trds.

---

### `blp.bdtick()` — Intraday Ticks

Get tick-by-tick data.

```python
blp.bdtick(
    ticker='AAPL US Equity',
    dt='2024-01-15',
    session='',
    types=['TRADE'],
    timeout=1000,
)
```

**Returns:** DataFrame with tick data.

---

### `blp.earning()` — Earnings Breakdown

```python
blp.earning(
    ticker='AAPL US Equity',
    by='Geo',                          # 'Geo' or 'Product'
    Eqy_Fund_Year=2023,
    Number_Of_Periods=1,
)
```

**Returns:** DataFrame with earnings breakdown.

---

### `blp.dividend()` — Dividend Details

```python
blp.dividend(
    tickers=['AAPL US Equity', 'MSFT US Equity'],
    start_date='2024-01-01',
    end_date='2024-12-31',
)
```

**Returns:** DataFrame with dec_date, ex_date, rec_date, pay_date, dvd_amt, dvd_freq, dvd_type.

---

### `blp.subscribe()` — Real-Time Subscriptions

```python
async for snap in blp.subscribe(
    tickers=['AAPL US Equity'],
    flds=['Last_Price', 'Bid', 'Ask'],
    interval=1,
):
    print(snap)
```

---

### `blp.connect()` — Alternative Connection

```python
blp.connect(server_host='localhost', server_port=8194)
```

---

## Data Storage / Caching

If `BBG_ROOT` is set in `os.environ`, data is cached locally (Parquet for intraday bars).

```python
import os
os.environ['BBG_ROOT'] = 'C:/bbg_data'
```

**Note:** Local data must comply with Bloomberg Datafeed Addendum — data cannot leave the local PC.

---

## Market Hours Configuration

xbbg uses YAML files for market hour definitions:
- `markets/exch.yml` — Exchange market hours
- `markets/assets.yml` — Ticker-to-exchange mappings

Country code in ticker (e.g. `AU` in `BHP AU Equity`) maps to exchange.

Custom mappings: create `assets.yml` and `exch.yml` under `$BBG_ROOT/markets/`.

---

## Common Patterns

### Multi-ticker historical data

```python
tickers = ['AAPL US Equity', 'MSFT US Equity', 'GOOGL US Equity']
df = blp.bdh(tickers, 'PX_LAST', '2024-01-01', '2024-06-30')
# Returns MultiIndex columns: (ticker, field)
# Access: df['AAPL US Equity']['PX_LAST']
```

### Pivot for single field

```python
df = blp.bdh(tickers, 'PX_LAST', '2024-01-01', '2024-06-30')
prices = df.droplevel(1, axis=1)  # Drop field level since only one field
```

### Index constituents

```python
members = blp.bds('SPX Index', 'INDX_MEMBERS')
# Returns DataFrame with 'member_ticker_and_exchange_code' column
```

### Screen equities (BEQS)

```python
df = blp.beqs(screen_name='Core Capital Appreciation', screen_type='PRIVATE')
```

---

## Ticker Format Reference

| Asset | Format | Example |
|---|---|---|
| US Equity | `TICKER US Equity` | `AAPL US Equity` |
| Non-US Equity | `TICKER CC Equity` | `7974 JT Equity` |
| Index | `TICKER Index` | `SPX Index` |
| Currency | `CCCYYY Curncy` | `EURUSD Curncy` |
| Commodity | `TICKER Comdty` | `CL1 Comdty` |
| Corporate Bond | `ISSUER CPN MM/DD/YY Corp` | `AAPL 3.85 08/05/46 Corp` |
| Government Bond | `ISSUER CPN MM/DD/YY Govt` | `T 2.5 02/15/45 Govt` |
| Futures | `TICKER Comdty/Index` | `ESM0 Index` |

---

## xbbg vs raw blpapi

| Feature | xbbg | Raw blpapi |
|---|---|---|
| Ease of use | Very high | Moderate |
| Returns | pandas DataFrame | Raw Elements |
| Caching | Built-in (Parquet) | Manual |
| Overrides | Keyword args | Manual Element manipulation |
| Intraday | `bdib()` with market hours | Manual datetime handling |
| Subscriptions | Async iterator | Manual event loop |
| Control | Less | Full |
| Performance tuning | Limited | Full |
| Error handling | Simplified | Granular |
