# BLPAPI Python API Reference (v3.25.3)

> Source: https://bloomberg.github.io/blpapi-docs/python/3.25.3/
> Structured for AI-assisted development.

---

## Installation

```bash
pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
```

Supported Python: 3.8–3.12, Windows/macOS/Linux, 32+64-bit.

---

## Class Overview

| Class | Purpose |
|---|---|
| `Session` | Consumer session for requests and subscriptions |
| `SessionOptions` | Configuration for a session |
| `Service` | Represents a Bloomberg service |
| `Request` | A single request to a service |
| `Event` | Container for messages from API |
| `Message` | A single message within an event |
| `Element` | Represents data items within messages/requests |
| `CorrelationId` | Identifies requests/subscriptions |
| `SubscriptionList` | List of subscriptions |
| `Name` | Efficient string identifier for repeated lookups |
| `Identity` | User identity for authorization |
| `EventQueue` | Queue for event delivery |
| `EventDispatcher` | Dispatches events to handlers |

---

## Session

```python
class blpapi.Session(options=None, eventHandler=None, eventDispatcher=None)
```

### Two Modes
- **Synchronous** (no eventHandler): call `nextEvent()` to poll
- **Asynchronous** (with eventHandler): events delivered via callback

### Key Methods

| Method | Returns | Description |
|---|---|---|
| `start()` | bool | Start the session, block until connected |
| `startAsync()` | None | Start session asynchronously |
| `stop()` | None | Stop the session |
| `openService(name)` | bool | Open a service (blocking) |
| `openServiceAsync(name)` | CorrelationId | Open a service (non-blocking) |
| `getService(name)` | Service | Get an opened service |
| `sendRequest(request, identity=None, correlationId=None, eventQueue=None)` | CorrelationId | Send a request |
| `subscribe(subscriptionList)` | None | Subscribe to streaming data |
| `resubscribe(subscriptionList)` | None | Modify existing subscriptions |
| `unsubscribe(subscriptionList)` | None | Cancel subscriptions |
| `cancel(correlationId)` | None | Cancel a request |
| `nextEvent(timeout=0)` | Event | Get next event (synchronous only) |
| `awaitEvent()` | Event | Async-compatible nextEvent |

### Subscription States

| State | Value | Description |
|---|---|---|
| UNSUBSCRIBED | 0 | Terminated by API |
| SUBSCRIBING | 1 | Initiated, no updates yet |
| SUBSCRIBED | 2 | Updates flowing |
| CANCELLED | 3 | Terminated by application |
| PENDING_CANCELLATION | 4 | Cancellation pending |

### Usage Example

```python
import blpapi

options = blpapi.SessionOptions()
options.setServerHost("localhost")
options.setServerPort(8194)

session = blpapi.Session(options)
session.start()
session.openService("//blp/refdata")

service = session.getService("//blp/refdata")
request = service.createRequest("ReferenceDataRequest")
request.append("securities", "IBM US Equity")
request.append("fields", "PX_LAST")
session.sendRequest(request)

for event in session:
    for msg in event:
        print(msg)
    if event.eventType() == blpapi.Event.RESPONSE:
        break

session.stop()
```

---

## SessionOptions

```python
class blpapi.SessionOptions()
```

### Key Methods

| Method | Description |
|---|---|
| `setServerHost(host)` | Set Bloomberg server host (default "localhost") |
| `setServerPort(port)` | Set port (default 8194) |
| `setServerAddress(host, port, index)` | Set server at index |
| `setConnectTimeout(ms)` | Connection timeout in milliseconds |
| `setDefaultSubscriptionService(service)` | Default subscription service |
| `setDefaultTopicPrefix(prefix)` | Default topic prefix |
| `setMaxPendingRequests(n)` | Max concurrent pending requests |
| `setAuthenticationOptions(authOptions)` | Authentication configuration |
| `setAutoRestartOnDisconnection(bool)` | Auto-reconnect |

---

## Service

```python
class blpapi.Service
```

### Key Methods

| Method | Returns | Description |
|---|---|---|
| `createRequest(operationName)` | Request | Create a new request |
| `createAuthorizationRequest()` | Request | Create an auth request |
| `name()` | str | Service name |
| `description()` | str | Service description |
| `numOperations()` | int | Number of operations |
| `getOperation(index)` | Operation | Get operation by index |
| `numEventDefinitions()` | int | Number of event definitions |

---

## Request

```python
class blpapi.Request
```

Created via `service.createRequest(operationName)`.

### Key Methods

| Method | Description |
|---|---|
| `set(name, value)` | Set a scalar element |
| `append(name, value)` | Append to an array element |
| `getElement(name)` | Get sub-element |
| `asElement()` | Get content as Element |
| `fromPy(dict)` | Format from a Python dict |
| `toString()` | String representation |

### Usage

```python
# Method 1: set/append
request = service.createRequest("ReferenceDataRequest")
request.append("securities", "IBM US Equity")
request.append("securities", "AAPL US Equity")
request.append("fields", "PX_LAST")
request.append("fields", "VOLUME")

# Method 2: fromPy
request = service.createRequest("HistoricalDataRequest")
request.fromPy({
    "securities": ["IBM US Equity"],
    "fields": ["PX_LAST", "VOLUME"],
    "startDate": "20240101",
    "endDate": "20240131",
    "periodicitySelection": "DAILY"
})
```

---

## Event

```python
class blpapi.Event
```

### Event Types

| Attribute | Value | Description |
|---|---|---|
| `ADMIN` | 1 | Admin events |
| `SESSION_STATUS` | 2 | Session lifecycle |
| `SUBSCRIPTION_STATUS` | 3 | Subscription lifecycle |
| `REQUEST_STATUS` | 4 | Request status |
| `RESPONSE` | 5 | Final response |
| `PARTIAL_RESPONSE` | 6 | Partial response |
| `SUBSCRIPTION_DATA` | 8 | Streaming data |
| `SERVICE_STATUS` | 9 | Service lifecycle |
| `TIMEOUT` | 10 | Timeout |
| `AUTHORIZATION_STATUS` | 11 | Auth status |

### Key Methods

| Method | Returns | Description |
|---|---|---|
| `eventType()` | int | Event type constant |
| `__iter__()` | Iterator[Message] | Iterate over messages |

### Usage

```python
for event in session:
    eventType = event.eventType()
    for msg in event:
        if eventType == blpapi.Event.RESPONSE or eventType == blpapi.Event.PARTIAL_RESPONSE:
            # process response
            pass
        elif eventType == blpapi.Event.SUBSCRIPTION_DATA:
            # process streaming data
            pass
    if eventType == blpapi.Event.RESPONSE:
        break
```

---

## Message

```python
class blpapi.Message
```

### Key Methods

| Method | Returns | Description |
|---|---|---|
| `messageType()` | Name | Message type identifier |
| `correlationIds()` | list[CorrelationId] | Associated correlation IDs |
| `correlationId(index=0)` | CorrelationId | Get specific correlation ID |
| `numCorrelationIds()` | int | Number of correlation IDs |
| `hasElement(name)` | bool | Check if element exists |
| `getElement(name)` | Element | Get sub-element |
| `getElementAsBool(name)` | bool | Get as boolean |
| `getElementAsFloat(name)` | float | Get as float |
| `getElementAsInteger(name)` | int | Get as integer |
| `getElementAsString(name)` | str | Get as string |
| `asElement()` | Element | Get content as Element |
| `toPy()` | dict | Convert to Python dict |
| `toString()` | str | String representation |

---

## Element

```python
class blpapi.Element
```

Represents values within messages and requests. Can be: scalar, array, sequence, or choice.

### Key Methods

| Method | Returns | Description |
|---|---|---|
| `name()` | Name | Element name |
| `datatype()` | int | Data type (see DataType) |
| `numValues()` | int | Number of values |
| `numElements()` | int | Number of sub-elements |
| `isComplexType()` | bool | Is sequence/choice |
| `isArray()` | bool | Is array type |
| `isNull()` | bool | Is null |
| `hasElement(name)` | bool | Has sub-element |
| `getElement(nameOrIndex)` | Element | Get sub-element |
| `getValueAsBool(index=0)` | bool | Get value as bool |
| `getValueAsFloat(index=0)` | float | Get value as float |
| `getValueAsInteger(index=0)` | int | Get value as int |
| `getValueAsString(index=0)` | str | Get value as string |
| `getValueAsDatetime(index=0)` | datetime | Get value as datetime |
| `getValueAsElement(index=0)` | Element | Get value as Element |
| `getElementAsBool(name)` | bool | Get sub-element as bool |
| `getElementAsFloat(name)` | float | Get sub-element as float |
| `getElementAsInteger(name)` | int | Get sub-element as int |
| `getElementAsString(name)` | str | Get sub-element as string |
| `getElementAsDatetime(name)` | datetime | Get sub-element as datetime |
| `setValue(value, index=0)` | None | Set value |
| `setElement(name, value)` | None | Set sub-element value |
| `appendValue(value)` | None | Append to array |
| `appendElement()` | Element | Append element to array |
| `fromPy(value)` | None | Format from Python object |
| `toPy()` | Any | Convert to Python object |

### Accessing Data

```python
# Scalar
price = element.getValueAsFloat()

# Array
for i in range(element.numValues()):
    val = element.getValueAsFloat(i)

# Sequence
subElement = element.getElement("fieldName")
value = subElement.getValueAsString()

# Shorthand with __getitem__
price = element["PX_LAST"]
security = element["security"]
```

---

## CorrelationId

```python
class blpapi.CorrelationId(value=None)
```

Used to associate requests/subscriptions with responses.

```python
# Integer-based
cid = blpapi.CorrelationId(42)

# Object-based
cid = blpapi.CorrelationId(my_object)

# Usage
session.sendRequest(request, correlationId=cid)
# Later, in response:
msg.correlationId()  # returns the CorrelationId
msg.correlationId().value()  # returns 42 or my_object
```

---

## SubscriptionList

```python
class blpapi.SubscriptionList()
```

### Key Methods

| Method | Description |
|---|---|
| `add(topic, fields, options, correlationId)` | Add a subscription |
| `size()` | Number of subscriptions |
| `clear()` | Remove all entries |
| `topicStringAt(index)` | Get topic at index |
| `correlationIdAt(index)` | Get CorrelationId at index |

### Usage

```python
subscriptions = blpapi.SubscriptionList()
subscriptions.add("IBM US Equity", "LAST_PRICE,BID,ASK", "interval=1.0", blpapi.CorrelationId(1))
subscriptions.add("AAPL US Equity", "LAST_PRICE,BID,ASK", "interval=1.0", blpapi.CorrelationId(2))
session.subscribe(subscriptions)
```

---

## Name

```python
class blpapi.Name(nameString)
```

Efficient identifier for repeated string lookups. Define once, reuse.

```python
LAST_PRICE = blpapi.Name("LAST_PRICE")
SECURITY_DATA = blpapi.Name("securityData")
FIELD_DATA = blpapi.Name("fieldData")

# Use in element access
if msg.hasElement(SECURITY_DATA):
    secData = msg.getElement(SECURITY_DATA)
```

---

## Exceptions

| Exception | Description |
|---|---|
| `blpapi.Exception` | Base exception |
| `blpapi.InvalidArgumentException` | Bad argument |
| `blpapi.InvalidStateException` | Bad state (e.g. nextEvent on async) |
| `blpapi.InvalidConversionException` | Type conversion error |
| `blpapi.NotFoundException` | Element/service not found |
| `blpapi.FieldNotFoundException` | Field not found |
| `blpapi.IndexOutOfRangeException` | Array index out of bounds |
| `blpapi.DuplicateCorrelationIdException` | Reused CorrelationId |
| `blpapi.UnknownErrorException` | Unknown error |
| `blpapi.UnsupportedOperationException` | Unsupported operation |

---

## DataType Constants

| Constant | Value | Python Type |
|---|---|---|
| `DataType.BOOL` | — | bool |
| `DataType.CHAR` | — | str (single char) |
| `DataType.BYTE` | — | bytes |
| `DataType.INT32` | — | int |
| `DataType.INT64` | — | int |
| `DataType.FLOAT32` | — | float |
| `DataType.FLOAT64` | — | float |
| `DataType.STRING` | — | str |
| `DataType.DATE` | — | datetime.date |
| `DataType.TIME` | — | datetime.time |
| `DataType.DATETIME` | — | datetime.datetime |
| `DataType.ENUMERATION` | — | Name |
| `DataType.SEQUENCE` | — | Element (complex) |
| `DataType.CHOICE` | — | Element (complex) |
| `DataType.BYTEARRAY` | — | bytes |

---

## Common Patterns

### Synchronous Request/Response Loop

```python
done = False
while not done:
    event = session.nextEvent(500)
    for msg in event:
        if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
            process_message(msg)
        if event.eventType() == blpapi.Event.RESPONSE:
            done = True
```

### Asynchronous Event Handler

```python
def event_handler(event, session):
    for msg in event:
        if event.eventType() == blpapi.Event.SUBSCRIPTION_DATA:
            cid = msg.correlationId().value()
            if msg.hasElement("LAST_PRICE"):
                price = msg.getElementAsFloat("LAST_PRICE")
                print(f"[{cid}] Price: {price}")

session = blpapi.Session(options, eventHandler=event_handler)
```

### Iterating Over Session (Synchronous)

```python
for event in session:
    for msg in event:
        process(msg)
    if event.eventType() == blpapi.Event.RESPONSE:
        break
```
