"""CLI entrypoint for market data ingestion, Elliott Wave analysis, and charting."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running directly via `python3 src/market/cli.py`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from market.chart_generator import render_elliott_chart
from market.data_store import MarketDataStore
from market.elliott_wave import analyze_elliott_impulse


def main() -> None:
    parser = argparse.ArgumentParser(description="Market Data & Elliott Wave CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Fetch OHLCV data from yfinance into SQLite")
    p_ingest.add_argument("--symbol", required=True, help="Ticker symbol (e.g. AAPL, SPY, BTC-USD)")
    p_ingest.add_argument("--period", default="1y", help="yfinance period (e.g. 6mo, 1y, 2y, 5y)")
    p_ingest.add_argument("--interval", default="1d", help="Bar interval (e.g. 1d, 1wk, 1h)")

    p_elliott = sub.add_parser("elliott", help="Run Elliott Wave 1-2-3-4-5 + Fibonacci extension study")
    p_elliott.add_argument("--symbol", required=True, help="Ticker symbol")
    p_elliott.add_argument("--interval", default="1d", help="Bar interval")
    p_elliott.add_argument("--threshold", type=float, default=5.0, help="ZigZag reversal threshold in percent")
    p_elliott.add_argument("--limit", type=int, default=250, help="Max recent bars to analyze")

    p_chart = sub.add_parser("chart", help="Generate Elliott Wave candlestick PNG chart")
    p_chart.add_argument("--symbol", required=True, help="Ticker symbol")
    p_chart.add_argument("--interval", default="1d", help="Bar interval")
    p_chart.add_argument("--threshold", type=float, default=5.0, help="ZigZag reversal threshold in percent")
    p_chart.add_argument("--limit", type=int, default=250, help="Max recent bars to plot")
    p_chart.add_argument("--output", default=None, help="Optional custom output PNG path")

    args = parser.parse_args()
    store = MarketDataStore()

    try:
        if args.command == "ingest":
            result = store.ingest_yfinance(
                symbol=args.symbol,
                period=args.period,
                interval=args.interval,
            )
            print(json.dumps(result, indent=2))
        elif args.command == "elliott":
            df = store.load_ohlcv(symbol=args.symbol, interval=args.interval, limit=args.limit)
            result = analyze_elliott_impulse(df, symbol=args.symbol, threshold_pct=args.threshold)
            print(json.dumps(result, indent=2))
        elif args.command == "chart":
            df = store.load_ohlcv(symbol=args.symbol, interval=args.interval, limit=args.limit)
            analysis = analyze_elliott_impulse(df, symbol=args.symbol, threshold_pct=args.threshold)
            chart_path = render_elliott_chart(
                df=df,
                analysis=analysis,
                interval=args.interval,
                output_path=args.output,
            )
            print(
                json.dumps(
                    {
                        "status": "success",
                        "symbol": analysis["symbol"],
                        "chart_path": str(chart_path),
                        "impulse": analysis["impulse"],
                    },
                    indent=2,
                )
            )
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
