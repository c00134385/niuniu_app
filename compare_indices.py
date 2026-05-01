import sys
from pathlib import Path

import pandas as pd

from index_backtest.data_loader import fetch_index_last_year
from index_backtest.engine import run_backtest, to_dataframe
from index_backtest.models import BacktestConfig
from index_backtest.strategy import CloseBuyOpenSellStrategy


def setup_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, OSError):
                pass


def setup_pandas_display() -> None:
    pd.set_option("display.unicode.east_asian_width", True)
    pd.set_option("display.unicode.ambiguous_as_wide", True)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")


def main() -> None:
    setup_console()
    setup_pandas_display()
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    index_universe = {
        "000300": "沪深300",
        "000905": "中证500",
        "000852": "中证1000",
        "399006": "创业板指",
    }
    config = BacktestConfig(initial_cash=10_000.0, fee_rate=0.0, slippage_rate=0.0)
    strategy = CloseBuyOpenSellStrategy()

    results = []
    for code, name in index_universe.items():
        print(f"加载数据并回测: {name} ({code})")
        ohlcv = fetch_index_last_year(code)
        result = run_backtest(code, name, ohlcv, strategy, config)
        results.append(result)

    result_df = to_dataframe(results)
    print("\n横向对比结果（策略 vs 首次买入后持有）")
    print(result_df.to_string(index=False))

    output = output_dir / "index_backtest_comparison.csv"
    result_df.to_csv(output, index=False, encoding="utf-8-sig")
    print(f"\n结果已导出: {output.resolve()}")


if __name__ == "__main__":
    main()

