"""
Bloomberg Real-Time Subscription Example
==========================================
Subscribes to streaming market data for given securities.
Uses: //blp/mktdata (subscription paradigm)

Requirements:
    pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

import blpapi
import time
from datetime import datetime


def subscribe_market_data(
    securities: list[str],
    fields: list[str] = None,
    interval: float = 1.0,
    duration_seconds: int = 60,
):
    """
    Subscribe to real-time market data and print updates.

    Args:
        securities: List of Bloomberg tickers
        fields: List of streaming fields (default: LAST_PRICE, BID, ASK, VOLUME)
        interval: Conflation interval in seconds
        duration_seconds: How long to run the subscription
    """
    if fields is None:
        fields = ["LAST_PRICE", "BID", "ASK", "VOLUME"]

    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/mktdata"):
        session.stop()
        raise ConnectionError("Failed to open //blp/mktdata service.")

    subscriptions = blpapi.SubscriptionList()
    fields_str = ",".join(fields)
    options_str = f"interval={interval}"

    for i, sec in enumerate(securities):
        subscriptions.add(sec, fields_str, options_str, blpapi.CorrelationId(i))
        print(f"Subscribing to {sec} (CorrelationId={i})")

    session.subscribe(subscriptions)

    print(f"\nListening for {duration_seconds} seconds...\n")
    print(f"{'Time':<12} {'Security':<20} ", end="")
    for fld in fields:
        print(f"{fld:<15}", end="")
    print()
    print("-" * (32 + 15 * len(fields)))

    start_time = time.time()

    try:
        while time.time() - start_time < duration_seconds:
            event = session.nextEvent(1000)
            for msg in event:
                if event.eventType() == blpapi.Event.SUBSCRIPTION_DATA:
                    cid = msg.correlationId().value()
                    security = securities[cid] if cid < len(securities) else "Unknown"
                    now = datetime.now().strftime("%H:%M:%S")

                    print(f"{now:<12} {security:<20} ", end="")
                    for fld in fields:
                        if msg.hasElement(fld):
                            try:
                                val = msg.getElementAsFloat(fld)
                                print(f"{val:<15.4f}", end="")
                            except Exception:
                                val = msg.getElementAsString(fld)
                                print(f"{val:<15}", end="")
                        else:
                            print(f"{'N/A':<15}", end="")
                    print()

                elif event.eventType() == blpapi.Event.SUBSCRIPTION_STATUS:
                    msg_type = msg.messageType()
                    cid = msg.correlationId().value()
                    security = securities[cid] if cid < len(securities) else "Unknown"
                    print(f"[STATUS] {security}: {msg_type}")

    except KeyboardInterrupt:
        print("\nInterrupted by user.")

    finally:
        session.unsubscribe(subscriptions)
        session.stop()
        print("\nSubscription stopped.")


def subscribe_async(
    securities: list[str],
    fields: list[str] = None,
    interval: float = 1.0,
    duration_seconds: int = 60,
    callback=None,
):
    """
    Subscribe to real-time data using async event handler.

    Args:
        securities: List of Bloomberg tickers
        fields: List of streaming fields
        interval: Conflation interval in seconds
        duration_seconds: How long to run
        callback: Function(security, field_dict) called on each update
    """
    if fields is None:
        fields = ["LAST_PRICE", "BID", "ASK", "VOLUME"]

    if callback is None:
        def callback(security, data):
            print(f"{datetime.now():%H:%M:%S} | {security}: {data}")

    def event_handler(event, session):
        if event.eventType() == blpapi.Event.SUBSCRIPTION_DATA:
            for msg in event:
                cid = msg.correlationId().value()
                security = securities[cid] if cid < len(securities) else "Unknown"
                data = {}
                for fld in fields:
                    if msg.hasElement(fld):
                        try:
                            data[fld] = msg.getElementAsFloat(fld)
                        except Exception:
                            data[fld] = msg.getElementAsString(fld)
                if data:
                    callback(security, data)

    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options, eventHandler=event_handler)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/mktdata"):
        session.stop()
        raise ConnectionError("Failed to open //blp/mktdata service.")

    subscriptions = blpapi.SubscriptionList()
    fields_str = ",".join(fields)
    options_str = f"interval={interval}"

    for i, sec in enumerate(securities):
        subscriptions.add(sec, fields_str, options_str, blpapi.CorrelationId(i))

    session.subscribe(subscriptions)

    print(f"Async subscription running for {duration_seconds}s...")
    try:
        time.sleep(duration_seconds)
    except KeyboardInterrupt:
        print("\nInterrupted.")
    finally:
        session.unsubscribe(subscriptions)
        session.stop()
        print("Subscription stopped.")


if __name__ == "__main__":
    print("=" * 60)
    print("Bloomberg Real-Time Subscription Example")
    print("=" * 60)

    tickers = ["IBM US Equity", "AAPL US Equity", "SPX Index"]
    fields = ["LAST_PRICE", "BID", "ASK", "VOLUME"]

    print(f"\nSubscribing to: {tickers}")
    print(f"Fields: {fields}")
    print("Duration: 30 seconds\n")

    try:
        subscribe_market_data(tickers, fields, interval=2.0, duration_seconds=30)
    except Exception as e:
        print(f"Error: {e}")
