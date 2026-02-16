from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import confusion_matrix


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_price_and_signals(close: pd.Series, bt: pd.DataFrame, outpath: Path) -> None:
    fig, ax1 = plt.subplots(figsize=(12, 5))
    ax1.plot(close.loc[bt.index], label="PX_LAST", color="black", linewidth=1.2)
    ax1.set_title("TTF Front (price) with model position")
    ax1.set_ylabel("Price")

    pos = bt["pos"]
    long_idx = pos[pos > 0].index
    short_idx = pos[pos < 0].index
    ax1.scatter(long_idx, close.loc[long_idx], s=8, color="green", alpha=0.6, label="Long")
    ax1.scatter(short_idx, close.loc[short_idx], s=8, color="red", alpha=0.6, label="Short")
    ax1.legend(loc="upper left")

    ax2 = ax1.twinx()
    ax2.plot(bt.index, bt["p_up"], color="blue", alpha=0.35, label="P(up)")
    ax2.set_ylabel("P(up)")
    ax2.set_ylim(0, 1)
    _save(fig, outpath)


def plot_equity(bt: pd.DataFrame, outpath: Path, benchmark_equity: pd.Series | None = None, benchmark_label: str = "Benchmark") -> None:
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(bt.index, bt["strat_equity"], label="Strategy")
    ax.plot(bt.index, bt["bh_equity"], label="Buy & hold", alpha=0.7)
    if benchmark_equity is not None and not benchmark_equity.empty:
        ax.plot(benchmark_equity.index, benchmark_equity.values, label=benchmark_label, alpha=0.8)
    ax.set_title("Equity curve")
    ax.set_ylabel("Equity")
    ax.legend()
    _save(fig, outpath)


def plot_drawdown(bt: pd.DataFrame, outpath: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 3))
    ax.fill_between(bt.index, bt["drawdown"], 0, color="crimson", alpha=0.25)
    ax.set_title("Drawdown (strategy)")
    ax.set_ylabel("Drawdown")
    _save(fig, outpath)


def plot_confusion(y_true: pd.Series, p_up: pd.Series, outpath: Path) -> None:
    y_pred = (p_up >= 0.5).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(4.8, 4.0))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax)
    ax.set_title("Confusion matrix (0=down, 1=up)")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    _save(fig, outpath)


def plot_logreg_coeffs(model, feature_names: list[str], outpath: Path, top_n: int = 25) -> None:
    try:
        clf = model.named_steps["clf"]
        coef = np.ravel(getattr(clf, "coef_", np.array([])))
    except Exception:
        return
    if coef.size != len(feature_names):
        return

    s = pd.Series(coef, index=feature_names)
    s = s.reindex(s.abs().sort_values(ascending=False).head(top_n).index)[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(s.index, s.values, color=["#2c7fb8" if v >= 0 else "#d95f0e" for v in s.values])
    ax.set_title("LogReg feature coefficients (top |coef|)")
    ax.axvline(0, color="black", linewidth=0.8)
    _save(fig, outpath)
