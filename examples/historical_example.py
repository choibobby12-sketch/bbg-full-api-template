"""
Bloomberg Historical Data Example
===================================
Fetches end-of-day historical data for given securities.
Uses: //blp/refdata → HistoricalDataRequest

Requirements:
    pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

import blpapi
import pandas as pd
from datetime import datetime, timedelta


def get_historical_data(
    securities: list[str],
    fields: list[str],
    start_date: str,
    end_date: str,
    periodicity: str = "DAILY",
    adjust_splits: bool = True,
    adjust_normal: bool = True,
    adjust_abnormal: bool = True,
    non_trading_day_fill: str = "ACTIVE_DAYS_ONLY",
    currency: str = None,
    max_data_points: int = None,
) -> dict[str, pd.DataFrame]:
    """
    Fetch historical end-of-day data.

    Args:
        securities: List of Bloomberg tickers
        fields: List of field mnemonics (max 25 per request)
        start_date: Start date as "YYYYMMDD"
        end_date: End date as "YYYYMMDD"
        periodicity: DAILY, WEEKLY, MONTHLY, QUARTERLY, SEMI_ANNUALLY, YEARLY
        adjust_splits: Adjust for stock splits
        adjust_normal: Adjust for normal cash distributions
        adjust_abnormal: Adjust for abnormal cash distributions
        non_trading_day_fill: ACTIVE_DAYS_ONLY, NON_TRADING_WEEKDAYS, ALL_CALENDAR_DAYS
        currency: Override currency (e.g. "USD")
        max_data_points: Max number of data points to return

    Returns:
        Dict of {security: DataFrame} where each DataFrame has date index and field columns.
    """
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
    request = ref_data_svc.createRequest("HistoricalDataRequest")

    for sec in securities:
        request.append("securities", sec)
    for fld in fields:
        request.append("fields", fld)

    request.set("periodicityAdjustment", "ACTUAL")
    request.set("periodicitySelection", periodicity)
    request.set("startDate", start_date)
    request.set("endDate", end_date)
    request.set("nonTradingDayFillOption", non_trading_day_fill)
    request.set("adjustmentSplit", adjust_splits)
    request.set("adjustmentNormal", adjust_normal)
    request.set("adjustmentAbnormal", adjust_abnormal)

    if currency:
        request.set("currency", currency)
    if max_data_points:
        request.set("maxDataPoints", max_data_points)

    session.sendRequest(request)

    results = {}

    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                security_data = msg.getElement("securityData")
                security = security_data.getElementAsString("security")

                if security_data.hasElement("securityError"):
                    error = security_data.getElement("securityError")
                    print(f"Error for {security}: {error.getElementAsString('message')}")
                    continue

                field_data_array = security_data.getElement("fieldData")
                rows = []
                for i in range(field_data_array.numValues()):
                    field_data = field_data_array.getValueAsElement(i)
                    row = {}
                    row["date"] = field_data.getElementAsDatetime("date")
                    for fld in fields:
                        if field_data.hasElement(fld):
                            try:
                                row[fld] = field_data.getElementAsFloat(fld)
                            except Exception:
                                row[fld] = field_data.getElement(fld).getValueAsString()
                        else:
                            row[fld] = None
                    rows.append(row)

                df = pd.DataFrame(rows)
                if not df.empty:
                    df["date"] = pd.to_datetime(df["date"])
                    df = df.set_index("date")
                results[security] = df

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()
    return results


def get_historical_data_combined(
    securities: list[str],
    fields: list[str],
    start_date: str,
    end_date: str,
    **kwargs,
) -> pd.DataFrame:
    """
    Fetch historical data and combine into a single DataFrame with MultiIndex columns.

    Returns:
        DataFrame with date index and (security, field) MultiIndex columns.
    """
    data = get_historical_data(securities, fields, start_date, end_date, **kwargs)

    if not data:
        return pd.DataFrame()

    frames = {}
    for security, df in data.items():
        for col in df.columns:
            frames[(security, col)] = df[col]

    result = pd.DataFrame(frames)
    result.columns = pd.MultiIndex.from_tuples(result.columns, names=["security", "field"])
    return result


if __name__ == "__main__":
    print("=" * 60)
    print("Bloomberg Historical Data Example")
    print("=" * 60)

    tickers = ["IBM US Equity", "AAPL US Equity"]
    fields = ["PX_LAST", "OPEN", "HIGH", "LOW", "VOLUME"]

    end = datetime.now()
    start = end - timedelta(days=30)
    start_date = start.strftime("%Y%m%d")
    end_date = end.strftime("%Y%m%d")

    print(f"\nFetching: {fields}")
    print(f"For: {tickers}")
    print(f"Period: {start_date} to {end_date}\n")

    try:
        data = get_historical_data(tickers, fields, start_date, end_date)
        for security, df in data.items():
            print(f"\n--- {security} ---")
            print(df.tail(10).to_string())
            filename = f"output/historical_{security.replace(' ', '_')}.csv"
            df.to_csv(filename)
            print(f"Saved to {filename}")
    except Exception as e:
        print(f"Error: {e}")
