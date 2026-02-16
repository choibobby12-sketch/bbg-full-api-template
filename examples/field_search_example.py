"""
Bloomberg Field Search Example
================================
Search for available fields by keyword using the API Field Service.
Uses: //blp/apiflds → FieldSearchRequest, FieldInfoRequest

Requirements:
    pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

import blpapi
import pandas as pd


def search_fields(keyword: str, max_results: int = 50) -> pd.DataFrame:
    """
    Search Bloomberg fields by keyword.

    Args:
        keyword: Search term (e.g. "last price", "volatility", "dividend")
        max_results: Maximum results to return

    Returns:
        DataFrame with field id, mnemonic, description, datatype.
    """
    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/apiflds"):
        session.stop()
        raise ConnectionError("Failed to open //blp/apiflds service.")

    apiflds_svc = session.getService("//blp/apiflds")
    request = apiflds_svc.createRequest("FieldSearchRequest")
    request.set("searchSpec", keyword)
    request.set("returnFieldDocumentation", True)

    session.sendRequest(request)

    rows = []
    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                field_data = msg.getElement("fieldData")
                for i in range(min(field_data.numValues(), max_results)):
                    field = field_data.getValueAsElement(i)
                    row = {
                        "id": field.getElementAsString("id") if field.hasElement("id") else "",
                        "mnemonic": field.getElementAsString("mnemonic") if field.hasElement("mnemonic") else "",
                        "description": field.getElementAsString("description") if field.hasElement("description") else "",
                        "datatype": field.getElementAsString("datatype") if field.hasElement("datatype") else "",
                    }
                    if field.hasElement("documentation"):
                        row["documentation"] = field.getElementAsString("documentation")
                    rows.append(row)

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()
    return pd.DataFrame(rows)


def get_field_info(field_ids: list[str]) -> pd.DataFrame:
    """
    Get detailed information about specific fields.

    Args:
        field_ids: List of field mnemonics (e.g. ["PX_LAST", "VOLUME"])

    Returns:
        DataFrame with field details.
    """
    session_options = blpapi.SessionOptions()
    session_options.setServerHost("localhost")
    session_options.setServerPort(8194)

    session = blpapi.Session(session_options)

    if not session.start():
        raise ConnectionError("Failed to start Bloomberg session.")

    if not session.openService("//blp/apiflds"):
        session.stop()
        raise ConnectionError("Failed to open //blp/apiflds service.")

    apiflds_svc = session.getService("//blp/apiflds")
    request = apiflds_svc.createRequest("FieldInfoRequest")

    for fld in field_ids:
        request.append("id", fld)
    request.set("returnFieldDocumentation", True)

    session.sendRequest(request)

    rows = []
    done = False
    while not done:
        event = session.nextEvent(5000)
        for msg in event:
            if event.eventType() in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                field_data = msg.getElement("fieldData")
                for i in range(field_data.numValues()):
                    field = field_data.getValueAsElement(i)
                    row = {}
                    for attr in ["id", "mnemonic", "description", "datatype", "documentation", "categoryName"]:
                        if field.hasElement(attr):
                            row[attr] = field.getElementAsString(attr)
                    rows.append(row)

        if event.eventType() == blpapi.Event.RESPONSE:
            done = True

    session.stop()
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("=" * 60)
    print("Bloomberg Field Search Example")
    print("=" * 60)

    try:
        print("\n--- Searching for 'volatility' fields ---")
        df = search_fields("volatility", max_results=20)
        print(df.to_string())

        print("\n--- Field info for PX_LAST, VOLUME, VOLATILITY_30D ---")
        df2 = get_field_info(["PX_LAST", "VOLUME", "VOLATILITY_30D"])
        print(df2.to_string())

    except Exception as e:
        print(f"Error: {e}")
