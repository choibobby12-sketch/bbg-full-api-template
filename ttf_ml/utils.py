from __future__ import annotations

import datetime as dt


def parse_date(s: str) -> dt.date:
    s = str(s).strip()
    if len(s) == 8 and s.isdigit():
        return dt.datetime.strptime(s, "%Y%m%d").date()
    return dt.date.fromisoformat(s)


def yyyymmdd(d: dt.date) -> str:
    return d.strftime("%Y%m%d")

