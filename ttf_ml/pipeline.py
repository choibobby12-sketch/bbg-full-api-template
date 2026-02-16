from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score

from ttf_ml.backtest import run_backtest, summarize_benchmark, summarize_performance
from ttf_ml.data import fetch_bbg_bdh, make_synthetic_benchmark, make_synthetic_curve
from ttf_ml.features import build_features, make_feature_matrix
from ttf_ml.modeling import eval_classifier, fit_classifier, walk_forward_proba
from ttf_ml.plots import (
    plot_confusion,
    plot_drawdown,
    plot_equity,
    plot_logreg_coeffs,
    plot_price_and_signals,
)


def run_pipeline(
    *,
    start: dt.date,
    end: dt.date,
    tickers: list[str],
    outdir: Path,
    use_cache: bool,
    refresh_cache: bool,
    offline: bool,
    make_plots: bool,
    retrain_every: int,
    benchmark_ticker: str | None,
) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "data").mkdir(parents=True, exist_ok=True)
    (outdir / "charts").mkdir(parents=True, exist_ok=True)
    cache_dir = outdir / "cache"

    fields = ["PX_LAST", "PX_OPEN", "PX_HIGH", "PX_LOW", "VOLUME", "OPEN_INT"]

    if offline:
        raw = make_synthetic_curve(tickers=tickers, start=start, end=end)
        source = "synthetic"
    else:
        raw = fetch_bbg_bdh(
            tickers=tickers,
            fields=fields,
            start=start,
            end=end,
            cache_dir=cache_dir,
            use_cache=use_cache,
            refresh_cache=refresh_cache,
        )
        source = "bbg_bdh"

    raw.to_parquet(outdir / "data" / "raw_bdh.parquet", index=True)

    benchmark_close = None
    benchmark_label = None
    if benchmark_ticker:
        if offline:
            benchmark_close = make_synthetic_benchmark(pd.DatetimeIndex(raw.index))
            benchmark_label = "Synthetic Benchmark"
        else:
            bench = fetch_bbg_bdh(
                tickers=[benchmark_ticker],
                fields=["PX_LAST"],
                start=start,
                end=end,
                cache_dir=cache_dir,
                use_cache=use_cache,
                refresh_cache=refresh_cache,
            )
            col = f"{benchmark_ticker}|PX_LAST"
            if col in bench.columns:
                benchmark_close = bench[col].astype(float)
                benchmark_label = benchmark_ticker

    feats = build_features(raw, tickers=tickers)
    feats = feats.dropna(subset=["close", "next_ret_1", "y_up"])
    feats.to_parquet(outdir / "data" / "features.parquet", index=True)

    X, y, next_ret = make_feature_matrix(feats)

    # Hold out last 20% for test (simple, robust default).
    split = int(len(feats) * 0.8)
    X_tr, X_te = X.iloc[:split], X.iloc[split:]
    y_tr, y_te = y.iloc[:split], y.iloc[split:]
    next_ret_te = next_ret.iloc[split:]

    # 1) Train metrics and a stable CV estimate on the initial train segment.
    fit = fit_classifier(X_tr, y_tr, n_splits=5)
    base_model = fit.model
    joblib.dump(base_model, outdir / "model.joblib")

    tr_metrics = eval_classifier(base_model, X_tr, y_tr)
    te_metrics_static = eval_classifier(base_model, X_te, y_te)

    # 2) Walk-forward (expanding window) for out-of-sample probabilities.
    p_up, last_model = walk_forward_proba(X=X, y=y, start_idx=split, retrain_every=retrain_every)
    joblib.dump(last_model, outdir / "model_last.joblib")

    wf_auc = float(roc_auc_score(y_te.loc[p_up.index], p_up))
    wf_acc = float(accuracy_score(y_te.loc[p_up.index], (p_up >= 0.5).astype(int)))

    bt = run_backtest(p_up=p_up, next_ret_1=next_ret_te, thr_long=0.55, thr_short=0.45, cost_per_unit_change=0.0002)

    bench_equity = None
    bench_perf = {}
    bench_corr = None
    if benchmark_close is not None and benchmark_label is not None:
        bench_next_ret = benchmark_close.pct_change().shift(-1)
        bench_next_ret = bench_next_ret.reindex(bt.index)
        bench_ret = bench_next_ret.dropna()
        if not bench_ret.empty:
            bench_equity = (1.0 + bench_ret).cumprod()
            bench_perf = summarize_benchmark(bench_equity)

            # Correlation on overlapping dates
            overlap = bt["strat_ret"].reindex(bench_ret.index).dropna()
            if not overlap.empty:
                bench_corr = float(overlap.corr(bench_ret.loc[overlap.index]))

            bench_df = pd.DataFrame({"close": benchmark_close.reindex(bt.index), "next_ret_1": bench_next_ret})
            bench_df.to_parquet(outdir / "data" / "benchmark.parquet", index=True)

    bt.to_parquet(outdir / "data" / "predictions.parquet", index=True)

    perf = summarize_performance(bt)
    metrics = {
        "source": source,
        "tickers": tickers,
        "start": str(start),
        "end": str(end),
        "n_rows": int(len(feats)),
        "retrain_every_days": int(retrain_every),
        "benchmark": benchmark_label,
        "benchmark_corr_to_strategy": bench_corr,
        "cv_auc_mean": fit.cv_auc_mean,
        "cv_auc_std": fit.cv_auc_std,
        "train": tr_metrics,
        "test_static_single_fit": te_metrics_static,
        "test_walkforward": {"auc": wf_auc, "acc": wf_acc},
        "backtest": perf,
        "benchmark_backtest_like": bench_perf,
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    if make_plots:
        front_close = raw[f"{tickers[0]}|PX_LAST"].astype(float)
        plot_price_and_signals(front_close, bt, outdir / "charts" / "price_and_signals.png")
        plot_equity(bt, outdir / "charts" / "equity_curve.png", benchmark_equity=bench_equity, benchmark_label=benchmark_label or "Benchmark")
        plot_drawdown(bt, outdir / "charts" / "drawdown.png")
        plot_confusion(y_te.loc[p_up.index], p_up, outdir / "charts" / "confusion_matrix.png")
        plot_logreg_coeffs(last_model, list(X.columns), outdir / "charts" / "feature_importance.png")

    # Small console summary for quick feedback.
    summary = pd.DataFrame(
        {
            "metric": [
                "cv_auc_mean",
                "test_auc",
                "test_acc",
                "bt_total_return",
                "bt_buyhold_return",
                "bench_total_return",
                "bt_max_drawdown",
            ],
            "value": [
                fit.cv_auc_mean,
                te_metrics_static["auc"],
                te_metrics_static["acc"],
                perf.get("total_return", float("nan")),
                perf.get("buyhold_return", float("nan")),
                bench_perf.get("total_return", float("nan")) if bench_perf else float("nan"),
                perf.get("max_drawdown", float("nan")),
            ],
        }
    )
    summary.to_csv(outdir / "summary.csv", index=False)
