from __future__ import annotations

import numpy as np
import pandas as pd


def positions_from_proba(p_up: pd.Series, thr_long: float = 0.55, thr_short: float = 0.45) -> pd.Series:
    pos = pd.Series(0.0, index=p_up.index)
    pos[p_up >= thr_long] = 1.0
    pos[p_up <= thr_short] = -1.0
    return pos


def run_backtest(
    *,
    p_up: pd.Series,
    next_ret_1: pd.Series,
    thr_long: float = 0.55,
    thr_short: float = 0.45,
    cost_per_unit_change: float = 0.0002,
) -> pd.DataFrame:
    """
    next_ret_1 is aligned to the feature date t as the return from t -> t+1.
    Strategy return at t is position(t) * next_ret_1(t) minus trading cost from position changes.
    """
    df = pd.DataFrame(index=p_up.index)
    df["p_up"] = p_up.astype(float)
    df["next_ret_1"] = next_ret_1.astype(float)
    df["pos"] = positions_from_proba(df["p_up"], thr_long=thr_long, thr_short=thr_short)

    # Trading cost proportional to change in position (0->1 costs 1 unit, -1->1 costs 2 units).
    dpos = (df["pos"] - df["pos"].shift(1)).abs().fillna(0.0)
    df["cost"] = cost_per_unit_change * dpos

    df["strat_ret"] = (df["pos"] * df["next_ret_1"]) - df["cost"]
    df["bh_ret"] = df["next_ret_1"]

    df = df.dropna(subset=["next_ret_1"])
    df["strat_equity"] = (1.0 + df["strat_ret"]).cumprod()
    df["bh_equity"] = (1.0 + df["bh_ret"]).cumprod()

    peak = df["strat_equity"].cummax()
    df["drawdown"] = (df["strat_equity"] / peak) - 1.0
    return df


def summarize_performance(bt: pd.DataFrame) -> dict[str, float]:
    if bt.empty:
        return {}
    total = float(bt["strat_equity"].iloc[-1] - 1.0)
    bh_total = float(bt["bh_equity"].iloc[-1] - 1.0)
    dd = float(bt["drawdown"].min())
    hit = float((bt["strat_ret"] > 0).mean())
    avg_turnover = float((bt["pos"] - bt["pos"].shift(1)).abs().fillna(0.0).mean())
    return {
        "total_return": total,
        "buyhold_return": bh_total,
        "max_drawdown": dd,
        "hit_rate": hit,
        "avg_abs_pos_change": avg_turnover,
    }


def summarize_benchmark(bench_equity: pd.Series) -> dict[str, float]:
    if bench_equity is None or bench_equity.empty:
        return {}
    eq = bench_equity.dropna()
    if eq.empty:
        return {}
    peak = eq.cummax()
    dd = float((eq / peak - 1.0).min())
    return {"total_return": float(eq.iloc[-1] - 1.0), "max_drawdown": dd}
