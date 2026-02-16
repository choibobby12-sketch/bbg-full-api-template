from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

from ttf_ml.pipeline import run_pipeline
from ttf_ml.utils import parse_date


def _default_tickers(n: int = 6) -> list[str]:
    return [f"TZT{i} Comdty" for i in range(1, n + 1)]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="TTF technical-analysis ML pipeline (xbbg/Bloomberg).")
    p.add_argument("--start", default="2014-01-01", help="Start date (YYYY-MM-DD or YYYYMMDD).")
    p.add_argument("--end", default=dt.date.today().isoformat(), help="End date (YYYY-MM-DD or YYYYMMDD).")
    p.add_argument(
        "--tickers",
        default=",".join(_default_tickers()),
        help='Comma-separated tickers (default: "TZT1..TZT6 Comdty").',
    )
    p.add_argument("--refresh-cache", action="store_true", help="Ignore cache and refetch Bloomberg history.")
    p.add_argument("--no-cache", action="store_true", help="Do not read/write cache.")
    p.add_argument("--offline", action="store_true", help="Use synthetic data instead of Bloomberg (smoke-test mode).")
    p.add_argument("--no-plots", action="store_true", help="Skip chart generation.")
    p.add_argument("--retrain-every", type=int, default=20, help="Walk-forward refit frequency in trading days.")
    p.add_argument("--benchmark", default="SPX Index", help='Benchmark ticker (default: "SPX Index"). Use "" to disable.')
    p.add_argument("--outdir", default="output", help="Output directory.")
    args = p.parse_args(argv)

    start = parse_date(args.start)
    end = parse_date(args.end)
    tickers = [t.strip() for t in args.tickers.split(",") if t.strip()]
    outdir = Path(args.outdir)

    run_pipeline(
        start=start,
        end=end,
        tickers=tickers,
        outdir=outdir,
        use_cache=not args.no_cache,
        refresh_cache=args.refresh_cache,
        offline=args.offline,
        make_plots=not args.no_plots,
        retrain_every=args.retrain_every,
        benchmark_ticker=(args.benchmark.strip() or None),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
