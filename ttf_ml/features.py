from __future__ import annotations

import numpy as np
import pandas as pd


def _ema(s: pd.Series, span: int) -> pd.Series:
    return s.ewm(span=span, adjust=False, min_periods=span).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    up = delta.clip(lower=0.0)
    down = (-delta).clip(lower=0.0)
    rs = _ema(up, period) / _ema(down, period).replace(0, np.nan)
    return 100.0 - (100.0 / (1.0 + rs))


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low).abs(),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.rolling(period, min_periods=period).mean()


def build_features(raw: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    """
    Builds features to predict next-day direction of the *front* contract (tickers[0]).
    Expects columns like "{TICKER}|PX_LAST".
    """
    if not tickers:
        raise ValueError("tickers must be non-empty")

    front = tickers[0]
    c = raw[f"{front}|PX_LAST"].astype(float)
    o = raw.get(f"{front}|PX_OPEN", pd.Series(index=raw.index, dtype=float)).astype(float)
    h = raw.get(f"{front}|PX_HIGH", pd.Series(index=raw.index, dtype=float)).astype(float)
    l = raw.get(f"{front}|PX_LOW", pd.Series(index=raw.index, dtype=float)).astype(float)
    v = raw.get(f"{front}|VOLUME", pd.Series(index=raw.index, dtype=float)).astype(float)
    oi = raw.get(f"{front}|OPEN_INT", pd.Series(index=raw.index, dtype=float)).astype(float)

    # If OHLC fields are missing, fall back to close so we still get usable features.
    o = o.fillna(c)
    h = h.fillna(c)
    l = l.fillna(c)

    out = pd.DataFrame(index=raw.index)
    out["close"] = c
    out["ret_1"] = c.pct_change()
    out["ret_5"] = c.pct_change(5)
    out["ret_10"] = c.pct_change(10)
    out["vol_10"] = out["ret_1"].rolling(10, min_periods=10).std()
    out["z_20"] = (c - c.rolling(20, min_periods=20).mean()) / c.rolling(20, min_periods=20).std()
    out["sma_10"] = c.rolling(10, min_periods=10).mean()
    out["sma_50"] = c.rolling(50, min_periods=50).mean()
    out["sma_ratio"] = out["sma_10"] / out["sma_50"] - 1.0

    ema12 = _ema(c, 12)
    ema26 = _ema(c, 26)
    out["macd"] = ema12 - ema26
    out["macd_signal"] = _ema(out["macd"], 9)
    out["macd_hist"] = out["macd"] - out["macd_signal"]
    out["rsi_14"] = rsi(c, 14)

    out["hl_range"] = (h - l) / c
    out["oc_ret"] = (c / o) - 1.0
    out["atr_14"] = atr(h, l, c, 14) / c

    out["vol_log"] = np.log(v.replace(0, np.nan))
    out["oi_log"] = np.log(oi.replace(0, np.nan))
    out["vol_chg_5"] = out["vol_log"].diff(5)
    out["oi_chg_5"] = out["oi_log"].diff(5)

    # Curve / term-structure features from generics (TZT1..TZTn):
    closes = {}
    for t in tickers:
        col = f"{t}|PX_LAST"
        if col in raw.columns:
            closes[t] = raw[col].astype(float)
    if len(closes) >= 2:
        front_close = closes[front]
        others = [t for t in tickers[1:] if t in closes]
        for t in others:
            out[f"spr_{t}_1"] = (closes[t] - front_close) / front_close
        last = others[-1] if others else None
        if last is not None:
            out["curve_slope"] = (closes[last] - front_close) / front_close / max(1, len(others))
        if len(others) >= 2:
            t2 = others[0]
            t3 = others[1]
            out["curve_curv_123"] = (closes[t3] - 2 * closes[t2] + front_close) / front_close

    # Targets (next day):
    out["next_ret_1"] = c.pct_change().shift(-1)
    out["y_up"] = (out["next_ret_1"] > 0).astype(int)

    # Drop obvious infinities, keep NaNs for later trimming.
    out = out.replace([np.inf, -np.inf], np.nan)
    return out


def make_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    feature_cols = [c for c in df.columns if c not in ("y_up", "next_ret_1")]
    X = df[feature_cols]
    y = df["y_up"].astype(int)
    next_ret = df["next_ret_1"].astype(float)
    return X, y, next_ret
