# BLPAPI Core Developer Guide — Complete Reference

> Source: Bloomberg Open API Core Developer Guide v1.6 (8/30/2016)
> This is a structured summary for AI-assisted development. For the full PDF, see:
> https://data.bloomberglp.com/professional/sites/10/2017/03/BLPAPI-Core-Developer-Guide.pdf

---

## Related Documents

| Document | Purpose |
|---|---|
| Core User Guide | End-user API usage |
| Enterprise User Guide | Server API / B-PIPE usage |
| Enterprise Developer Guide | Enterprise app development |
| Publishing User Guide | Data publishing usage |
| Publishing Developer Guide | Publishing app development |
| Reference Guide — Bloomberg Services and Schemas | Full schema reference |

---

## 1. About This Guide

The Core Developer Guide is the starting point for learning Bloomberg API libraries. It covers Desktop API, Server API, B-PIPE, and Platform products. Enterprise products require additional authentication, authorization, and permissioning.

### 1.1 API Features

**Languages:** Java, C/C++, .NET (C#), Perl, Python, COM Data Control (Excel). Java, .NET, C++ share identical object models.

**Key Features:**
- Lightweight, high-performance interfaces
- Extensible service-oriented data model (subscribe + request-response)
- Summary events on subscription (current state + streaming updates)
- Canonical data format (self-describing, typed fields)
- Thread-safe and thread-aware
- 32-bit and 64-bit support
- Bandwidth-optimized (chunking, conflation)

**Request Size Restrictions:**
- Reference data: max 400 fields per request
- Historical data: max 25 fields per request
- Securities split into groups of 10, fields into groups of 128
- Default MaxPendingRequests = 1,024

### 1.2 The Three Paradigms

| Paradigm | Description | Example Service |
|---|---|---|
| **Request/Response** | Issue a Request → receive PARTIAL_RESPONSE(s) + final RESPONSE | `//blp/refdata` |
| **Subscription** | Create subscription → receive stream of SUBSCRIPTION_DATA until cancelled | `//blp/mktdata` |
| **Publishing** | Publish page/record data for distribution | Bloomberg Platform |

---

## 2. Subscription Overview

Subscriptions are for data that changes frequently/unpredictably. Core subscription services:
- `//blp/mktdata` — Market data
- `//blp/mktbar` — Market bar data
- `//blp/mktvwap` — Custom VWAP

### 2.1 Basic Steps to Subscribe

1. `session.start()` — Establish connection
2. `session.openService("//blp/mktdata")` — Open service
3. Build `SubscriptionList` — add securities, fields, options, correlation IDs
4. `session.subscribe(subscriptionList)` — Submit subscriptions
5. Handle events: `SUBSCRIPTION_DATA` for data, `SUBSCRIPTION_STATUS` for status

### 2.2 Subscription Life Cycle

| Phase | Description |
|---|---|
| **Startup** | `subscribe()` generates success/failure Events |
| **Data Delivery** | `SUBSCRIPTION_DATA` Events with Messages (may contain more fields than requested) |
| **Modification** | `resubscribe()` modifies by CorrelationId |
| **Cancellation** | `unsubscribe()` cancels by CorrelationId |
| **Failure** | `SUBSCRIPTION_STATUS` Event describes the problem |

### 2.3 Building a Subscription

Four parts:
1. **Service name** — e.g. `"//blp/mktdata"` (or default from SessionOptions)
2. **Topic** — instrument identifier, e.g. `"IBM US Equity"` or `"/cusip/097023105"`
3. **Fields** — comma-separated, e.g. `"LAST_PRICE,BID,ASK"`
4. **Options** — e.g. `"interval=2.0"` for conflated updates every 2 seconds

```python
subscriptions = blpapi.SubscriptionList()
subscriptions.add(
    "IBM US Equity",           # topic
    "LAST_PRICE,BID,ASK",     # fields
    "interval=2.0",           # options
    blpapi.CorrelationId(1)   # correlation ID
)
session.subscribe(subscriptions)
```

### 2.4 Subscription Status Messages

| Status | Meaning |
|---|---|
| `SubscriptionStarted` | Success |
| `SubscriptionFailure` | Failed — check reason |
| `SubscriptionStreaming` | Data is now streaming |
| `SubscriptionTerminated` | Subscription ended |

### 2.5 Subscription Data Messages

Data arrives as `SUBSCRIPTION_DATA` Events containing Messages. Each Message has:
- One or more CorrelationIds
- Field values as Elements

```python
for msg in event:
    if msg.hasElement("LAST_PRICE"):
        last = msg.getElementAsFloat("LAST_PRICE")
    if msg.hasElement("BID"):
        bid = msg.getElementAsFloat("BID")
```

### 2.6 Snapshot Requests for Subscriptions

Snapshot requests provide a one-time view of subscription data from cache (lower latency).

---

## 3. Session Classes

### 3.1 SessionOptions

Configure session behavior:
- `setServerHost(host)` / `setServerPort(port)` — Connection target
- `setDefaultSubscriptionService(service)` — Default service for subscriptions
- `setMaxPendingRequests(n)` — Max concurrent requests (default 1024)

### 3.2 Session

Two modes:
- **Synchronous** — No eventHandler; call `nextEvent()` to poll
- **Asynchronous** — Provide eventHandler callback; events delivered on separate thread

```python
# Synchronous
session = blpapi.Session(options)
session.start()
# ... use session.nextEvent()

# Asynchronous
def eventHandler(event, session):
    for msg in event:
        print(msg)
session = blpapi.Session(options, eventHandler=eventHandler)
session.start()
```

### 3.3 Establishing a Connection

```python
sessionOptions = blpapi.SessionOptions()
sessionOptions.setServerHost("localhost")
sessionOptions.setServerPort(8194)
session = blpapi.Session(sessionOptions)
if not session.start():
    print("Failed to start session")
if not session.openService("//blp/refdata"):
    print("Failed to open service")
```

---

## 4. Data Requests (Request/Response)

The request/response paradigm:
1. Open the service
2. Create a Request
3. Populate the Request with securities and fields
4. Send the Request
5. Process PARTIAL_RESPONSE and RESPONSE Events

---

## 5. Bloomberg Services

### 5.1 Service Schemas

Each service has a schema describing its operations, request parameters, and response structure. Schemas are introspectable at runtime.

### 5.2 Accessing a Service

```python
session.openService("//blp/refdata")
refDataSvc = session.getService("//blp/refdata")
```

### 5.3 Market Data Service (`//blp/mktdata`)

- **Paradigm:** Subscription
- **Purpose:** Real-time streaming market data
- **Fields:** LAST_PRICE, BID, ASK, VOLUME, etc.
- Subscription-based only

### 5.4 Reference Data Service (`//blp/refdata`)

- **Paradigm:** Request/Response
- **Operations:** ReferenceDataRequest, HistoricalDataRequest, IntradayBarRequest, IntradayTickRequest

#### 5.4.1 Requesting Reference Data

```python
refDataSvc = session.getService("//blp/refdata")
request = refDataSvc.createRequest("ReferenceDataRequest")
request.append("securities", "IBM US Equity")
request.append("securities", "MSFT US Equity")
request.append("fields", "PX_LAST")
request.append("fields", "DS002")  # description
session.sendRequest(request)
```

#### 5.4.2 Handling Reference Data Messages

```python
for event in session:
    for msg in event:
        securityDataArray = msg.getElement("securityData")
        for i in range(securityDataArray.numValues()):
            securityData = securityDataArray.getValueAsElement(i)
            security = securityData.getElementAsString("security")
            fieldData = securityData.getElement("fieldData")
            px_last = fieldData.getElementAsFloat("PX_LAST")
```

#### 5.4.3 Bulk Data Messages

Some fields return arrays (e.g. dividend history). Access via:
```python
bulkField = fieldData.getElement("FIELD_NAME")
for j in range(bulkField.numValues()):
    row = bulkField.getValueAsElement(j)
    # row.getElementAsString("column_name")
```

### 5.5 Source Reference Service (`//blp/srcref`)

B-PIPE only. Provides reference data from specific sources.

### 5.6 Custom VWAP Service (`//blp/mktvwap`)

Subscription-based VWAP calculations.

### 5.7 Market Depth Data Service

B-PIPE only. Order book depth data.

### 5.8 Market Bar Service (`//blp/mktbar`)

Subscription-based OHLCV bar data at specified intervals.

### 5.9 Market List Service (`//blp/mktlist`)

B-PIPE only. Lists of securities (chains, indices, etc.).

### 5.10–5.14 API Field Service (`//blp/apiflds`)

Operations:
- **FieldListRequest** — Get list of all fields
- **FieldInfoRequest** — Get info about specific fields
- **FieldSearchRequest** — Search fields by keyword
- **CategorizedFieldSearchRequest** — Search fields by category

```python
apifldsSvc = session.getService("//blp/apiflds")
request = apifldsSvc.createRequest("FieldSearchRequest")
request.set("searchSpec", "last price")
request.set("returnFieldDocumentation", True)
session.sendRequest(request)
```

### 5.15 Instruments (`//blp/instruments`)

Security/curve/government lookup (like SECF on Terminal).

```python
instrSvc = session.getService("//blp/instruments")
request = instrSvc.createRequest("instrumentListRequest")
request.set("query", "IBM")
request.set("maxResults", 10)
session.sendRequest(request)
```

### 5.16 Page Data

Terminal page data access.

### 5.17 Technical Analysis

Request technical studies on securities.

### 5.18 Historical End-of-Day Study Request

```python
request = refDataSvc.createRequest("HistoricalDataRequest")
request.append("securities", "IBM US Equity")
request.append("fields", "PX_LAST")
request.append("fields", "OPEN")
request.set("periodicityAdjustment", "ACTUAL")
request.set("periodicitySelection", "DAILY")
request.set("startDate", "20240101")
request.set("endDate", "20240131")
request.set("maxDataPoints", 100)
session.sendRequest(request)
```

**Handling:**
```python
for msg in event:
    securityData = msg.getElement("securityData")
    fieldDataArray = securityData.getElement("fieldData")
    for i in range(fieldDataArray.numValues()):
        fieldData = fieldDataArray.getValueAsElement(i)
        date = fieldData.getElementAsString("date")
        px_last = fieldData.getElementAsFloat("PX_LAST")
```

### 5.19 Intraday Bar Study Request

```python
request = refDataSvc.createRequest("IntradayBarRequest")
request.set("security", "IBM US Equity")
request.set("eventType", "TRADE")
request.set("interval", 60)  # minutes
request.set("startDateTime", "2024-01-15T09:30:00")
request.set("endDateTime", "2024-01-15T16:00:00")
session.sendRequest(request)
```

**Response contains:** open, high, low, close, volume, numEvents, value for each bar.

### 5.20 Real-time Study Request

Technical analysis on streaming data.

---

## 6. Best Practices

1. **Name class** — Use `blpapi.Name` objects instead of strings for repeated lookups (faster)
2. **Session object** — Reuse sessions; don't create/destroy frequently
3. **EventQueue** — Use dedicated EventQueues for specific requests when needed
4. **Getting values** — Use typed getters (`getElementAsFloat`, etc.) instead of generic
5. **MaxEventQueueSize** — Set appropriately to avoid memory issues
6. **Message iterator** — Iterate directly: `for msg in event`
7. **CorrelationId** — Use application-managed IDs for clarity
8. **DateTime** — Bloomberg returns datetime objects; handle timezone awareness
9. **If chains** — Check `hasElement()` before accessing optional elements
10. **Invariants** — Avoid recomputing constants inside loops

---

## 7. Event Handling

### 7.1 Asynchronous vs. Synchronous

| Mode | How | When to Use |
|---|---|---|
| **Synchronous** | `session.nextEvent()` in a loop | Simple scripts, single-threaded |
| **Asynchronous** | `eventHandler` callback | Multi-threaded, GUI apps, high throughput |

### 7.2 Multiple Sessions

Use separate sessions for different services or data needs. Each session can have its own EventDispatcher.

---

## 8. Event Types

| Event Type | Int | Description |
|---|---|---|
| ADMIN | 1 | Admin events |
| SESSION_STATUS | 2 | Session lifecycle |
| SUBSCRIPTION_STATUS | 3 | Subscription lifecycle |
| REQUEST_STATUS | 4 | Request status updates |
| RESPONSE | 5 | Final response to a request |
| PARTIAL_RESPONSE | 6 | Partial response to a request |
| SUBSCRIPTION_DATA | 8 | Streaming data update |
| SERVICE_STATUS | 9 | Service lifecycle |
| TIMEOUT | 10 | Timeout on nextEvent() |
| AUTHORIZATION_STATUS | 11 | Auth status |
| RESOLUTION_STATUS | 12 | Resolution status |
| TOPIC_STATUS | 13 | Topic status (providers) |
| TOKEN_STATUS | 14 | Token generation status |
| REQUEST | 15 | Incoming request (providers) |

---

## 9. Error Codes

### 9.1 Common Error Message Codes

| Source | Code | Description |
|---|---|---|
| General | Various | See section 9.2.1 |
| API Error | Various | See section 9.2.2 |
| `//blp/apiauth` | Various | Authentication errors |
| `//blp/mktdata` | Various | Market data errors |
| `//blp/mktvwap` | Various | VWAP errors |
| `//blp/refdata` | Various | Reference data errors |

### 9.2 Key Error Patterns

- **SecurityError** — Bad ticker or no permission
- **FieldException** — Invalid field mnemonic
- **Timeout** — Request took too long
- **SessionTerminated** — Connection lost

```python
# Always check for errors in responses:
if securityData.hasElement("securityError"):
    error = securityData.getElement("securityError")
    print(f"Error: {error.getElementAsString('message')}")

if fieldData.hasElement("fieldExceptions"):
    fieldExceptions = fieldData.getElement("fieldExceptions")
    for i in range(fieldExceptions.numValues()):
        fe = fieldExceptions.getValueAsElement(i)
        fieldId = fe.getElementAsString("fieldId")
        errorInfo = fe.getElement("errorInfo")
        print(f"Field error {fieldId}: {errorInfo.getElementAsString('message')}")
```

---

## 10. Handling Reference Errors/Exceptions

Always handle:
1. **Security-level errors** — `securityData` element has `securityError`
2. **Field-level exceptions** — `fieldData` element has `fieldExceptions`
3. **Request-level errors** — `REQUEST_STATUS` event with error message

---

## 11. Request/Response Patterns

### 11.1 Historical Data

```python
request = refDataSvc.createRequest("HistoricalDataRequest")
request.append("securities", "IBM US Equity")
request.append("fields", "PX_LAST")
request.set("periodicitySelection", "DAILY")
request.set("startDate", "20240101")
request.set("endDate", "20241231")
```

**Periodicity options:** DAILY, WEEKLY, MONTHLY, QUARTERLY, SEMI_ANNUALLY, YEARLY

**Adjustment options:**
- `periodicityAdjustment`: ACTUAL, CALENDAR, FISCAL
- `adjustmentNormal`: True/False — adjust for normal cash distributions
- `adjustmentAbnormal`: True/False — adjust for abnormal distributions
- `adjustmentSplit`: True/False — adjust for splits

### 11.2 Intraday Bar Data

```python
request = refDataSvc.createRequest("IntradayBarRequest")
request.set("security", "IBM US Equity")
request.set("eventType", "TRADE")  # TRADE, BID, ASK, etc.
request.set("interval", 5)  # minutes
request.set("startDateTime", "2024-01-15T09:30:00")
request.set("endDateTime", "2024-01-15T16:00:00")
```

### 11.3 Intraday Tick Data

```python
request = refDataSvc.createRequest("IntradayTickRequest")
request.set("security", "IBM US Equity")
request.append("eventTypes", "TRADE")
request.append("eventTypes", "BID")
request.set("startDateTime", "2024-01-15T09:30:00")
request.set("endDateTime", "2024-01-15T10:00:00")
request.set("includeConditionCodes", True)
```

---

## 12. Converting from Excel Formulas

| Excel Formula | API Equivalent | Notes |
|---|---|---|
| `BDP()` streaming | `//blp/mktdata` subscription | Real-time |
| `BDP()` static | `ReferenceDataRequest` | One-time |
| `BDS()` | `ReferenceDataRequest` with bulk field | Returns array |
| `BDH()` | `HistoricalDataRequest` | Date range |
| `BDH()` intraday | `IntradayTickRequest` | Tick-level |
| `BDH()`/`BRB()` bars | `IntradayBarRequest` | OHLCV bars |
| `BEQS()` | `//blp/refdata` BEQS request | Equity screening |

---

## 13. Multi-Threading

- BLPAPI is thread-safe
- Use async sessions with EventDispatcher for multi-threaded apps
- Can combine reference and subscription data in one application
- Use CorrelationIds to distinguish responses from different requests

---

## 14. Troubleshooting

### Common Issues

1. **Connection failed** — Check host/port, Bloomberg running, network
2. **Service not available** — Check service name spelling, entitlements
3. **No data returned** — Check ticker format, field name, date range
4. **Timeout** — Increase timeout, reduce request size
5. **Permission denied** — Check Bloomberg entitlements

### Logging

```python
# Enable BLPAPI logging
blpapi.Logger.setLoggerLevel(blpapi.Logger.SEVERITY_DEBUG)
```
