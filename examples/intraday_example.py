"""
Bloomberg Intraday Data Example
=================================
Fetches intraday bar data and tick data for a given security.
Uses: //blp/refdata → IntradayBarRequest, IntradayTickRequest

Requirements:
    pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

import blpapi
import pandas as pd
from datetime import datetime, timedelta


def get_intraday_bars(
    security: str,
    event_type: str = "TRADE",
    interval: int = 5,
    start_datetime: str = None,
    end_datetime: str = None,
    adjust_splits: bool = True,
) -> pd.DataFrame:
    """
    Fetch intraday bar data.

    Args:
        security: Single Bloomberg ticker (e.g. "IBM US Equity")
        event_type: TRADE, BID, ASK, BID_BEST, ASK_BEST, MID_PRICE, AT_TRADE, BEST_BID, BEST_ASK
        interval: Bar size in minutes (1, 2, 3, 5, 10, 15, 30, 60)
        start_datetime: ISO format "YYYY-MM-DDTHH:MM:SS" (default: today market open)
        end_datetime: ISO format "YYYY-MM-DDTHH:MM:SS" (default: now)
        adjust_splits: Adjust for stock splits

    Returns:
        DataFrame with time index and OHLCV columns.
    """
    if end_datetime is None:
        end_datetime = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    if start_datetime is None:
        start_datetime = datetime.now().replace(hour=9, minute=30, second=0).strftime("%Y-%m-%dT%H:%M:%S")

    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/refdata"):
        session.stop()
        raise ConnectionError("Failed to open //blp/refdata service.")

    ref_data_svc = session.getService("//blp/refdata")
    request = ref_data_svc.createRequest("IntradayBarRequest")

    request.set("security", security)
    request.set("eventType", event_type)
    request.set("interval", interval)
    request.set("startDateTime", start_datetime)
    request.set("endDateTime", end_datetime)
    request.set("adjustmentSplit", adjust_splits)

    session.sendRequest(request)

    rows = []
    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                bar_data = msg.getElement("barData")
                bar_tick_data = bar_data.getElement("barTickData")

                for i in range(bar_tick_data.numValues()):
                    bar = bar_tick_data.getValueAsElement(i)
                    row = {
                        "time": bar.getElementAsDatetime("time"),
                        "open": bar.getElementAsFloat("open"),
                        "high": bar.getElementAsFloat("high"),
                        "low": bar.getElementAsFloat("low"),
                        "close": bar.getElementAsFloat("close"),
                        "volume": bar.getElementAsInteger("volume"),
                        "num_events": bar.getElementAsInteger("numEvents"),
                        "value": bar.getElementAsFloat("value"),
                    }
                    rows.append(row)

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()

    df = pd.DataFrame(rows)
    if not df.empty:
        df["time"] = pd.to_datetime(df["time"])
        df = df.set_index("time")
    return df


def get_intraday_ticks(
    security: str,
    event_types: list[str] = None,
    start_datetime: str = None,
    end_datetime: str = None,
    include_condition_codes: bool = False,
    include_exchange_codes: bool = False,
) -> pd.DataFrame:
    """
    Fetch tick-by-tick data.

    Args:
        security: Single Bloomberg ticker
        event_types: List of event types (default: ["TRADE"])
        start_datetime: ISO format
        end_datetime: ISO format
        include_condition_codes: Include trade condition codes
        include_exchange_codes: Include exchange codes

    Returns:
        DataFrame with tick data.
    """
    if event_types is None:
        event_types = ["TRADE"]
    if end_datetime is None:
        end_datetime = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    if start_datetime is None:
        start_datetime = (datetime.now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")

    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/refdata"):
        session.stop()
        raise ConnectionError("Failed to open //blp/refdata service.")

    ref_data_svc = session.getService("//blp/refdata")
    request = ref_data_svc.createRequest("IntradayTickRequest")

    request.set("security", security)
    for et in event_types:
        request.append("eventTypes", et)
    request.set("startDateTime", start_datetime)
    request.set("endDateTime", end_datetime)
    request.set("includeConditionCodes", include_condition_codes)
    request.set("includeExchangeCodes", include_exchange_codes)

    session.sendRequest(request)

    rows = []
    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                tick_data = msg.getElement("tickData")
                tick_data_array = tick_data.getElement("tickData")

                for i in range(tick_data_array.numValues()):
                    tick = tick_data_array.getValueAsElement(i)
                    row = {
                        "time": tick.getElementAsDatetime("time"),
                        "type": tick.getElementAsString("type"),
                        "value": tick.getElementAsFloat("value"),
                        "size": tick.getElementAsInteger("size"),
                    }
                    if include_condition_codes and tick.hasElement("conditionCodes"):
                        row["condition_codes"] = tick.getElementAsString("conditionCodes")
                    if include_exchange_codes and tick.hasElement("exchangeCode"):
                        row["exchange_code"] = tick.getElementAsString("exchangeCode")
                    rows.append(row)

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()

    df = pd.DataFrame(rows)
    if not df.empty:
        df["time"] = pd.to_datetime(df["time"])
        df = df.set_index("time")
    return df


if __name__ == "__main__":
    print("=" * 60)
    print("Bloomberg Intraday Data Example")
    print("=" * 60)

    security = "IBM US Equity"

    # Intraday bars
    print(f"\n--- 5-min bars for {security} ---")
    try:
        bars_df = get_intraday_bars(security, interval=5)
        print(bars_df.tail(10).to_string())
        bars_df.to_csv(f"output/intraday_bars_{security.replace(' ', '_')}.csv")
    except Exception as e:
        print(f"Error: {e}")

    # Intraday ticks
    print(f"\n--- Ticks for {security} (last hour) ---")
    try:
        ticks_df = get_intraday_ticks(security, event_types=["TRADE", "BID", "ASK"])
        print(ticks_df.tail(20).to_string())
        ticks_df.to_csv(f"output/intraday_ticks_{security.replace(' ', '_')}.csv")
    except Exception as e:
        print(f"Error: {e}")
