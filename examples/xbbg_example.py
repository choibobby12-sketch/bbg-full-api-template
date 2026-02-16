"""
xbbg Wrapper Examples
======================
Simpler Bloomberg data access using xbbg (wrapper around blpapi).
Demonstrates BDP, BDH, BDS, BDIB, subscriptions, and more.

Requirements:
    pip install xbbg blpapi
    Bloomberg Terminal or B-PIPE must be running.
"""

from xbbg import blp
import pandas as pd
from datetime import datetime, timedelta


def example_bdp():
    """BDP - Reference data (current/static values)."""
    print("\n--- BDP: Reference Data ---")
    df = blp.bdp(
        tickers=["AAPL US Equity", "MSFT US Equity", "GOOGL US Equity"],
        flds=["Security_Name", "PX_LAST", "GICS_Sector_Name", "CUR_MKT_CAP"],
    )
    print(df)
    return df


def example_bdp_with_override():
    """BDP with override - e.g. VWAP on a specific date."""
    print("\n--- BDP with Override ---")
    df = blp.bdp(
        tickers="AAPL US Equity",
        flds="Eqy_Weighted_Avg_Px",
        VWAP_Dt="20240115",
    )
    print(df)
    return df


def example_bdh():
    """BDH - Historical end-of-day data."""
    print("\n--- BDH: Historical Data ---")
    end = datetime.now().strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    df = blp.bdh(
        tickers=["SPX Index", "INDU Index"],
        flds=["PX_LAST", "OPEN", "HIGH", "LOW"],
        start_date=start,
        end_date=end,
    )
    print(df.tail(10))
    return df


def example_bdh_weekly():
    """BDH with weekly periodicity."""
    print("\n--- BDH: Weekly Data ---")
    df = blp.bdh(
        tickers="AAPL US Equity",
        flds=["PX_LAST", "VOLUME"],
        start_date="2024-01-01",
        end_date="2024-03-31",
        Per="W",
    )
    print(df)
    return df


def example_bdh_adjusted():
    """BDH adjusted for dividends and splits."""
    print("\n--- BDH: Adjusted for Splits/Dividends ---")
    df = blp.bdh(
        tickers="AAPL US Equity",
        flds="PX_LAST",
        start_date="20140601",
        end_date="20140615",
        CshAdjNormal=True,
        CshAdjAbnormal=True,
        CapChg=True,
    )
    print(df)
    return df


def example_bds():
    """BDS - Bulk data (e.g. dividend history)."""
    print("\n--- BDS: Dividend History ---")
    df = blp.bds(
        tickers="AAPL US Equity",
        flds="DVD_Hist_All",
        DVD_Start_Dt="20230101",
        DVD_End_Dt="20241231",
    )
    print(df)
    return df


def example_bdib():
    """BDIB - Intraday bars."""
    print("\n--- BDIB: Intraday Bars ---")
    today = datetime.now().strftime("%Y-%m-%d")
    df = blp.bdib(
        ticker="AAPL US Equity",
        dt=today,
    )
    if not df.empty:
        print(df.tail(10))
    else:
        print("No intraday data (market may be closed)")
    return df


def example_earnings():
    """Earnings breakdown by geography."""
    print("\n--- Earnings by Geography ---")
    df = blp.earning(
        ticker="AAPL US Equity",
        by="Geo",
        Eqy_Fund_Year=2023,
        Number_Of_Periods=1,
    )
    print(df)
    return df


def example_dividend():
    """Dividend details."""
    print("\n--- Dividend Details ---")
    df = blp.dividend(
        tickers=["AAPL US Equity", "MSFT US Equity"],
        start_date="2024-01-01",
        end_date="2024-12-31",
    )
    print(df)
    return df


if __name__ == "__main__":
    print("=" * 60)
    print("xbbg Examples")
    print("=" * 60)

    try:
        example_bdp()
        example_bdh()
        example_bdh_weekly()
        example_bdh_adjusted()
        example_bds()
        example_earnings()
        example_dividend()
    except Exception as e:
        print(f"\nError: {e}")
        print("Make sure Bloomberg Terminal is running and xbbg + blpapi are installed.")
