# Bloomberg Service Schemas Reference

> For AI-assisted development. Covers the main BLPAPI services, their operations, request parameters, and response structures.

---

## Service Overview

| Service | URI | Paradigm | Description |
|---|---|---|---|
| Reference Data | `//blp/refdata` | Request/Response | Reference, historical, intraday data |
| Market Data | `//blp/mktdata` | Subscription | Real-time streaming prices |
| Market Bar | `//blp/mktbar` | Subscription | Real-time OHLCV bars |
| Custom VWAP | `//blp/mktvwap` | Subscription | Custom VWAP calculations |
| API Fields | `//blp/apiflds` | Request/Response | Field metadata and search |
| Instruments | `//blp/instruments` | Request/Response | Security lookup |
| Technical Analysis | `//blp/tasvc` | Request/Response | Technical studies |
| Source Reference | `//blp/srcref` | Subscription | Source-specific reference data (B-PIPE) |
| Market Depth | `//blp/mktdepthdata` | Subscription | Order book depth (B-PIPE) |
| Market List | `//blp/mktlist` | Subscription | Security lists/chains (B-PIPE) |

---

## 1. Reference Data Service (`//blp/refdata`)

### 1.1 ReferenceDataRequest

Get current reference/static data for one or more securities.

**Request Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `securities` | String[] | Yes | Array of security identifiers (e.g. "IBM US Equity") |
| `fields` | String[] | Yes | Array of field mnemonics (e.g. "PX_LAST") |
| `overrides` | Override[] | No | Array of override name/value pairs |
| `returnEids` | Boolean | No | Return entitlement IDs |
| `returnFormattedValue` | Boolean | No | Return formatted string values |
| `useUTCTime` | Boolean | No | Use UTC timestamps |
| `forcedDelay` | Boolean | No | Force delayed data |

**Override structure:**
```python
overrides = request.getElement("overrides")
override1 = overrides.appendElement()
override1.setElement("fieldId", "VWAP_DT")
override1.setElement("value", "20240115")
```

**Response Structure:**
```
ReferenceDataResponse
├── securityData[] (array)
│   ├── security (string) — "IBM US Equity"
│   ├── eidData[] (if returnEids)
│   ├── securityError (if error)
│   │   ├── source (string)
│   │   ├── code (int)
│   │   ├── category (string)
│   │   ├── message (string)
│   │   └── subcategory (string)
│   └── fieldData (sequence)
│       ├── PX_LAST (float)
│       ├── ... other fields
│       └── fieldExceptions[] (if field errors)
│           ├── fieldId (string)
│           └── errorInfo
│               ├── source (string)
│               ├── code (int)
│               ├── category (string)
│               ├── message (string)
│               └── subcategory (string)
```

---

### 1.2 HistoricalDataRequest

Get end-of-day historical data.

**Request Parameters:**

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `securities` | String[] | Yes | — | Security identifiers |
| `fields` | String[] | Yes | — | Field mnemonics (max 25) |
| `startDate` | String | Yes | — | Format: "YYYYMMDD" |
| `endDate` | String | Yes | — | Format: "YYYYMMDD" |
| `periodicityAdjustment` | String | No | "ACTUAL" | ACTUAL, CALENDAR, FISCAL |
| `periodicitySelection` | String | No | "DAILY" | DAILY, WEEKLY, MONTHLY, QUARTERLY, SEMI_ANNUALLY, YEARLY |
| `currency` | String | No | — | Override currency (e.g. "USD") |
| `overrideOption` | String | No | — | OVERRIDE_OPTION_CLOSE for pricing source |
| `pricingOption` | String | No | — | PRICING_OPTION_PRICE or PRICING_OPTION_YIELD |
| `nonTradingDayFillOption` | String | No | "ACTIVE_DAYS_ONLY" | NON_TRADING_WEEKDAYS, ALL_CALENDAR_DAYS, ACTIVE_DAYS_ONLY |
| `nonTradingDayFillMethod` | String | No | — | PREVIOUS_VALUE, NIL_VALUE |
| `maxDataPoints` | Int | No | — | Limit number of data points |
| `adjustmentNormal` | Boolean | No | False | Adjust for normal cash distributions |
| `adjustmentAbnormal` | Boolean | No | False | Adjust for abnormal distributions |
| `adjustmentSplit` | Boolean | No | False | Adjust for splits |
| `adjustmentFollowDPDF` | Boolean | No | False | Follow DPDF settings |
| `calendarCodeOverride` | String | No | — | Calendar for date generation |
| `returnEids` | Boolean | No | False | Return entitlement IDs |

**Response Structure:**
```
HistoricalDataResponse
└── securityData (sequence)
    ├── security (string) — "IBM US Equity"
    ├── eidData[] (if requested)
    ├── securityError (if error)
    └── fieldData[] (array of sequences)
        ├── date (date) — 2024-01-15
        ├── PX_LAST (float) — 185.50
        ├── OPEN (float) — 184.00
        └── ... other requested fields
```

---

### 1.3 IntradayBarRequest

Get intraday OHLCV bar data.

**Request Parameters:**

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `security` | String | Yes | — | Single security (not array!) |
| `eventType` | String | Yes | — | TRADE, BID, ASK, BID_BEST, ASK_BEST, MID_PRICE, AT_TRADE, BEST_BID, BEST_ASK |
| `interval` | Int | Yes | — | Bar size in minutes (1, 2, 3, 5, 10, 15, 30, 60, etc.) |
| `startDateTime` | Datetime | Yes | — | ISO format: "2024-01-15T09:30:00" |
| `endDateTime` | Datetime | Yes | — | ISO format: "2024-01-15T16:00:00" |
| `gapFillInitialBar` | Boolean | No | False | Fill initial bar gaps |
| `adjustmentNormal` | Boolean | No | False | Adjust for normal dividends |
| `adjustmentAbnormal` | Boolean | No | False | Adjust for abnormal dividends |
| `adjustmentSplit` | Boolean | No | False | Adjust for splits |
| `adjustmentFollowDPDF` | Boolean | No | False | Follow DPDF |

**Response Structure:**
```
IntradayBarResponse
└── barData
    ├── eidData[] (if requested)
    └── barTickData[] (array)
        ├── time (datetime)
        ├── open (float)
        ├── high (float)
        ├── low (float)
        ├── close (float)
        ├── volume (int)
        ├── numEvents (int)
        └── value (float)
```

---

### 1.4 IntradayTickRequest

Get tick-by-tick data.

**Request Parameters:**

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `security` | String | Yes | — | Single security |
| `eventTypes` | String[] | Yes | — | TRADE, BID, ASK, BID_BEST, ASK_BEST, MID_PRICE, AT_TRADE, BEST_BID, BEST_ASK |
| `startDateTime` | Datetime | Yes | — | ISO format |
| `endDateTime` | Datetime | Yes | — | ISO format |
| `includeConditionCodes` | Boolean | No | False | Include trade condition codes |
| `includeNonPlottableEvents` | Boolean | No | False | Include non-plottable events |
| `includeExchangeCodes` | Boolean | No | False | Include exchange codes |
| `returnEids` | Boolean | No | False | Return entitlement IDs |
| `includeBrokerCodes` | Boolean | No | False | Include broker codes |
| `includeRpsCodes` | Boolean | No | False | Include RPS codes |
| `includeBicMicCodes` | Boolean | No | False | Include BIC/MIC codes |

**Response Structure:**
```
IntradayTickResponse
└── tickData
    ├── eidData[] (if requested)
    └── tickData[] (array)
        ├── time (datetime)
        ├── type (string) — TRADE / BID / ASK
        ├── value (float)
        ├── size (int)
        ├── conditionCodes (string, if requested)
        └── exchangeCode (string, if requested)
```

---

## 2. Market Data Service (`//blp/mktdata`)

### Subscription Format

```
"//blp/mktdata/ticker/SECURITY_IDENTIFIER?fields=FIELD1,FIELD2&interval=N"
```

Or via SubscriptionList:
```python
subscriptions.add("IBM US Equity", "LAST_PRICE,BID,ASK,VOLUME", "interval=5.0", correlationId)
```

### Subscription Options

| Option | Description |
|---|---|
| `interval=N` | Conflation interval in seconds (float) |
| `delayed` | Request delayed data |

### Common Streaming Fields

| Field | Description |
|---|---|
| LAST_PRICE | Last trade price |
| BID | Best bid |
| ASK | Best ask |
| MID | Mid price |
| VOLUME | Cumulative volume |
| OPEN | Opening price |
| HIGH | Session high |
| LOW | Session low |
| BEST_BID | Best bid (same as BID) |
| BEST_ASK | Best ask (same as ASK) |
| LAST_TRADE | Last trade details |
| SIZE_LAST_TRADE | Size of last trade |
| BID_SIZE | Bid size |
| ASK_SIZE | Ask size |

---

## 3. Market Bar Service (`//blp/mktbar`)

Subscription-based real-time bars.

```python
subscriptions.add("IBM US Equity", "OPEN,HIGH,LOW,CLOSE,VOLUME,NUMBER_OF_TICKS", "bar_size=5", correlationId)
```

| Option | Description |
|---|---|
| `bar_size=N` | Bar interval in minutes |

---

## 4. API Field Service (`//blp/apiflds`)

### 4.1 FieldSearchRequest

```python
request = apifldsSvc.createRequest("FieldSearchRequest")
request.set("searchSpec", "last price")
request.set("returnFieldDocumentation", True)
```

### 4.2 FieldInfoRequest

```python
request = apifldsSvc.createRequest("FieldInfoRequest")
request.append("id", "PX_LAST")
request.append("id", "VOLUME")
request.set("returnFieldDocumentation", True)
```

### 4.3 CategorizedFieldSearchRequest

```python
request = apifldsSvc.createRequest("CategorizedFieldSearchRequest")
request.set("searchSpec", "price")
```

**Response Structure (all field requests):**
```
fieldData[] (array)
├── id (string) — "PX_LAST"
├── mnemonic (string) — "PX_LAST"
├── description (string) — "Last Price"
├── documentation (string, if requested)
├── datatype (string) — "Double"
├── categoryName (string)
├── property (string)
└── overridesOnly (boolean)
```

---

## 5. Instruments Service (`//blp/instruments`)

### 5.1 instrumentListRequest

```python
request = instrSvc.createRequest("instrumentListRequest")
request.set("query", "IBM")
request.set("maxResults", 10)
```

### 5.2 curveListRequest

```python
request = instrSvc.createRequest("curveListRequest")
request.set("query", "USD Treasury")
request.set("maxResults", 10)
```

### 5.3 govtListRequest

```python
request = instrSvc.createRequest("govtListRequest")
request.set("query", "US Treasury")
request.set("partialMatch", True)
```

**Response Structure:**
```
results[] (array)
├── security (string) — "IBM US Equity"
└── description (string) — "International Business Machines Corp"
```

---

## 6. Common Patterns

### Security Identifier Formats

| Format | Example | Notes |
|---|---|---|
| Ticker | `IBM US Equity` | Most common |
| CUSIP | `/cusip/459200101` | US securities |
| ISIN | `/isin/US4592001014` | International |
| SEDOL | `/sedol1/2005973` | UK securities |
| FIGI | `/figi/BBG000BLNNH6` | OpenFIGI |
| Bloomberg ID | `/bbgid/BBG000BLNNH6` | Bloomberg ID |

### Asset Class Suffixes

| Suffix | Asset Class | Example |
|---|---|---|
| `Equity` | Stocks | `IBM US Equity` |
| `Corp` | Corporate bonds | `AAPL 3.85 08/05/46 Corp` |
| `Govt` | Government bonds | `T 2.5 02/15/45 Govt` |
| `Index` | Indices | `SPX Index` |
| `Curncy` | Currencies | `EUR Curncy` |
| `Comdty` | Commodities | `CL1 Comdty` |
| `Mtge` | Mortgages | Various |
| `Muni` | Municipal bonds | Various |
| `Pfd` | Preferred shares | Various |
