from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ttf_ml.utils import yyyymmdd


def _cache_key(tickers: list[str], fields: list[str], start: dt.date, end: dt.date) -> str:
    payload = {"tickers": tickers, "fields": fields, "start": yyyymmdd(start), "end": yyyymmdd(end)}
    b = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha1(b).hexdigest()[:16]


def _normalize_bdh(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    out.index = pd.to_datetime(out.index)
    out = out.sort_index()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = [f"{a}|{b}" for a, b in out.columns.to_list()]
    else:
        out.columns = [str(c) for c in out.columns]
    return out


def fetch_bbg_bdh(
    *,
    tickers: list[str],
    fields: list[str],
    start: dt.date,
    end: dt.date,
    cache_dir: Path,
    use_cache: bool = True,
    refresh_cache: bool = False,
) -> pd.DataFrame:
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = _cache_key(tickers, fields, start, end)
    cache_path = cache_dir / f"bdh_{key}.parquet"

    if use_cache and (not refresh_cache) and cache_path.exists():
        return pd.read_parquet(cache_path)

    try:
        from xbbg import blp  # type: ignore
    except Exception as e:
        raise RuntimeError("xbbg is required for this pipeline.") from e

    df = blp.bdh(
        tickers=tickers,
        flds=fields,
        start_date=yyyymmdd(start),
        end_date=yyyymmdd(end),
    )
    out = _normalize_bdh(df)
    if out.empty:
        raise RuntimeError(
            "Bloomberg returned no data. Is Terminal/B-PIPE running and do you have entitlements for these tickers?"
        )
    if use_cache:
        out.to_parquet(cache_path, index=True)
    return out


def make_synthetic_curve(
    *,
    tickers: list[str],
    start: dt.date,
    end: dt.date,
    seed: int = 7,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start=start, end=end)
    n = len(idx)
    if n < 50:
        raise ValueError("Need a wider date range for synthetic mode.")

    base = 25 + np.cumsum(rng.normal(0, 0.15, size=n))  # random walk
    base = np.maximum(base, 1.0)
    vol = rng.lognormal(mean=10.0, sigma=0.35, size=n)
    oi = rng.lognormal(mean=12.0, sigma=0.25, size=n)

    data: dict[str, np.ndarray] = {}
    for i, t in enumerate(tickers, start=1):
        slope = 0.02 * (i - 1)  # gentle contango
        noise = rng.normal(0, 0.05, size=n)
        px = base * (1.0 + slope) + noise
        data[f"{t}|PX_LAST"] = px
        data[f"{t}|PX_OPEN"] = px + rng.normal(0, 0.03, size=n)
        data[f"{t}|PX_HIGH"] = px + np.abs(rng.normal(0.1, 0.05, size=n))
        data[f"{t}|PX_LOW"] = px - np.abs(rng.normal(0.1, 0.05, size=n))
        data[f"{t}|VOLUME"] = vol * (1.0 + 0.1 * rng.normal(size=n))
        data[f"{t}|OPEN_INT"] = oi * (1.0 + 0.05 * rng.normal(size=n))

    df = pd.DataFrame(data, index=idx)
    df.index.name = "date"
    return df


def make_synthetic_benchmark(index: pd.DatetimeIndex, seed: int = 11) -> pd.Series:
    """
    Synthetic "benchmark" close series over the same index (for offline mode).
    """
    rng = np.random.default_rng(seed)
    n = len(index)
    level = 4000 + np.cumsum(rng.normal(0, 8.0, size=n))
    level = np.maximum(level, 500.0)
    s = pd.Series(level, index=index, name="benchmark_close")
    return s
