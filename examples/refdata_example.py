"""
Bloomberg Reference Data Example
=================================
Fetches current reference/static data for given securities.
Uses: //blp/refdata → ReferenceDataRequest

Requirements:
    pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

import blpapi
import pandas as pd
from datetime import datetime


def get_reference_data(securities: list[str], fields: list[str]) -> pd.DataFrame:
    """
    Fetch reference data for a list of securities and fields.

    Args:
        securities: List of Bloomberg tickers, e.g. ["IBM US Equity", "AAPL US Equity"]
        fields: List of field mnemonics, e.g. ["PX_LAST", "VOLUME", "SECURITY_NAME"]

    Returns:
        DataFrame with securities as rows and fields as columns.
    """
    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session. Is the Terminal running?")

    if not session.openService("//blp/refdata"):
        session.stop()
        raise ConnectionError("Failed to open //blp/refdata service.")

    ref_data_svc = session.getService("//blp/refdata")
    request = ref_data_svc.createRequest("ReferenceDataRequest")

    for sec in securities:
        request.append("securities", sec)
    for fld in fields:
        request.append("fields", fld)

    session.sendRequest(request)

    results = []

    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                security_data_array = msg.getElement("securityData")
                for i in range(security_data_array.numValues()):
                    security_data = security_data_array.getValueAsElement(i)
                    security = security_data.getElementAsString("security")

                    row = {"security": security}

                    if security_data.hasElement("securityError"):
                        error = security_data.getElement("securityError")
                        row["error"] = error.getElementAsString("message")
                    else:
                        field_data = security_data.getElement("fieldData")
                        for fld in fields:
                            if field_data.hasElement(fld):
                                row[fld] = field_data.getElement(fld).getValueAsString()
                            else:
                                row[fld] = None

                        if security_data.hasElement("fieldExceptions"):
                            field_exceptions = security_data.getElement("fieldExceptions")
                            for j in range(field_exceptions.numValues()):
                                fe = field_exceptions.getValueAsElement(j)
                                field_id = fe.getElementAsString("fieldId")
                                error_info = fe.getElement("errorInfo")
                                row[field_id] = f"ERROR: {error_info.getElementAsString('message')}"

                    results.append(row)

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()

    df = pd.DataFrame(results)
    if not df.empty:
        df = df.set_index("security")
    return df


def get_reference_data_with_overrides(
    securities: list[str],
    fields: list[str],
    overrides: dict[str, str] = None,
) -> pd.DataFrame:
    """
    Fetch reference data with optional overrides.

    Args:
        securities: List of Bloomberg tickers
        fields: List of field mnemonics
        overrides: Dict of override field_id -> value, e.g. {"VWAP_DT": "20240115"}

    Returns:
        DataFrame with results.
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
    request = ref_data_svc.createRequest("ReferenceDataRequest")

    for sec in securities:
        request.append("securities", sec)
    for fld in fields:
        request.append("fields", fld)

    if overrides:
        override_element = request.getElement("overrides")
        for field_id, value in overrides.items():
            override_entry = override_element.appendElement()
            override_entry.setElement("fieldId", field_id)
            override_entry.setElement("value", str(value))

    session.sendRequest(request)

    results = []
    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                security_data_array = msg.getElement("securityData")
                for i in range(security_data_array.numValues()):
                    security_data = security_data_array.getValueAsElement(i)
                    security = security_data.getElementAsString("security")
                    row = {"security": security}
                    if not security_data.hasElement("securityError"):
                        field_data = security_data.getElement("fieldData")
                        for fld in fields:
                            if field_data.hasElement(fld):
                                row[fld] = field_data.getElement(fld).getValueAsString()
                            else:
                                row[fld] = None
                    results.append(row)
        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()
    df = pd.DataFrame(results)
    if not df.empty:
        df = df.set_index("security")
    return df


if __name__ == "__main__":
    print("=" * 60)
    print("Bloomberg Reference Data Example")
    print("=" * 60)

    tickers = ["IBM US Equity", "AAPL US Equity", "MSFT US Equity"]
    fields = ["PX_LAST", "VOLUME", "SECURITY_NAME", "GICS_SECTOR_NAME"]

    print(f"\nFetching: {fields}")
    print(f"For: {tickers}\n")

    try:
        df = get_reference_data(tickers, fields)
        print(df.to_string())
        df.to_csv("output/refdata_output.csv")
        print("\nSaved to output/refdata_output.csv")
    except Exception as e:
        print(f"Error: {e}")
