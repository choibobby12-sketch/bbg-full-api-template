"""
masterprice.py
==============
Tiny helper for pulling a single "master" price from Bloomberg using xbbg.

Default: print the latest available PX_LAST for TZT1 (TTF) as of today.
"""

from __future__ import annotations

import argparse
import datetime as dt

from xbbg import blp


DEFAULT_TICKER = "TZT1 Comdty"
DEFAULT_FIELD = "PX_LAST"


def _fmt_date(d: dt.date) -> str:
    return d.strftime("%Y%m%d")


def _fmt_time(t: object) -> str | None:
    if t is None:
        return None
    if isinstance(t, dt.datetime):
        return t.astimezone().isoformat(timespec="seconds")
    if isinstance(t, dt.time):
        return t.replace(microsecond=0).isoformat()
    if isinstance(t, dt.date):
        return _fmt_date(t)
    s = str(t).strip()
    return s or None


def _first_present(row, candidates: list[str]) -> tuple[str, object] | tuple[None, None]:
    for c in candidates:
        if c in row and row[c] is not None and str(row[c]).strip() not in ("", "nan", "NaN", "None"):
            return c, row[c]
    return None, None


def fetch_price(ticker: str, field: str, lookback_days: int = 10) -> dict[str, object]:
    """
    Fetches a single price and (if available) a Bloomberg-provided timestamp for that price.

    Strategy:
      1) BDP for the value + common "last update / trade time" fields.
      2) If BDP doesn't return a value, BDH over a short lookback and take the last row (date only).
    """
    # Common timestamp-ish fields (availability varies by instrument + entitlements).
    ts_fields = [
        "LAST_UPDATE",
        "RT_LAST_UPDATE",
        "LAST_UPDATE_DT",
        "LAST_UPDATE_TIME",
        "LAST_TRADE_DT",
        "LAST_TRADE_TIME",
        "TRADE_DT",
        "TRADE_TIME",
        "PX_LAST_TIME",
        "TIME",
    ]

    df2 = blp.bdp(tickers=ticker, flds=[field, *ts_fields])
    if df2 is not None and not df2.empty:
        row = df2.iloc[0].to_dict()
        value = row.get(field)
        if value is not None and str(value).strip() not in ("", "nan", "NaN", "None"):
            ts_field, ts_value = _first_present(row, ts_fields)
            # Combine date+time if they come separately.
            if ts_field in ("LAST_UPDATE_DT", "LAST_TRADE_DT", "TRADE_DT") and ts_value is not None:
                time_field = ts_field.replace("_DT", "_TIME")
                if time_field in row and row[time_field] is not None:
                    ts_field = f"{ts_field}+{time_field}"
                    ts_value = f"{_fmt_time(ts_value)} {str(row[time_field]).strip()}"

            return {
                "ticker": ticker,
                "field": field,
                "value": value,
                "price_timestamp": _fmt_time(ts_value),
                "timestamp_field": ts_field,
                "source": "bdp",
                "meaning": "Point-in-time snapshot (PX_LAST) at the timestamp shown (if provided by Bloomberg).",
            }

    end = dt.date.today()
    start = end - dt.timedelta(days=lookback_days)
    df = blp.bdh(tickers=ticker, flds=field, start_date=_fmt_date(start), end_date=_fmt_date(end))
    if df is None or df.empty:
        raise RuntimeError("No data returned from Bloomberg.")

    last_idx = df.index[-1]
    if isinstance(last_idx, dt.date) and not isinstance(last_idx, dt.datetime):
        asof_date = last_idx
    else:
        # pandas Timestamp / datetime.datetime
        asof_date = last_idx.date()
    if getattr(df.columns, "nlevels", 1) == 2:
        value = df.iloc[-1][(ticker, field)]
    elif field in df.columns:
        value = df.iloc[-1][field]
    else:
        value = df.iloc[-1, 0]

    return {
        "ticker": ticker,
        "field": field,
        "value": value,
        "price_timestamp": _fmt_date(asof_date),
        "timestamp_field": "BDH date index",
        "source": "bdh",
        "meaning": "Daily observation for the as-of date (no intraday time in BDH output).",
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", default=DEFAULT_TICKER)
    p.add_argument("--field", default=DEFAULT_FIELD)
    args = p.parse_args(argv)

    r = fetch_price(args.ticker, args.field)
    ts = r.get("price_timestamp") or "N/A"
    print(f"{r['ticker']} {r['field']} @ {ts}: {r['value']}")
    print(f"source={r.get('source')} ts_field={r.get('timestamp_field')}")
    print(f"meaning={r.get('meaning')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
