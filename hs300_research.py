import sys
from datetime import date, timedelta
from pathlib import Path

import akshare as ak
import mplfinance as mpf
import pandas as pd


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


def get_hs300_last_year() -> pd.DataFrame:
    end_date = date.today()
    start_date = end_date - timedelta(days=365)

    try:
        df = ak.index_zh_a_hist(
            symbol="000300",
            period="daily",
            start_date=start_date.strftime("%Y%m%d"),
            end_date=end_date.strftime("%Y%m%d"),
        )
        return df
    except Exception:
        # Fallback to Sina source if Eastmoney is unavailable
        df = ak.stock_zh_index_daily(symbol="sh000300")
        df = df.reset_index().rename(columns={"date": "日期"})
        df["日期"] = pd.to_datetime(df["日期"])
        df = df[
            (df["日期"].dt.date >= start_date) & (df["日期"].dt.date <= end_date)
        ].copy()
        df = df.rename(
            columns={
                "open": "开盘",
                "high": "最高",
                "low": "最低",
                "close": "收盘",
                "volume": "成交量",
            }
        )
        df["日期"] = df["日期"].dt.strftime("%Y-%m-%d")
        return df


def build_kline_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Convert source data to mplfinance OHLCV format."""
    work = df.copy()

    if "日期" not in work.columns:
        raise ValueError("数据中缺少 `日期` 列，无法绘制K线。")

    # Handle both AKShare Eastmoney and Sina column naming styles.
    column_candidates = {
        "Open": ["开盘", "open"],
        "High": ["最高", "high"],
        "Low": ["最低", "low"],
        "Close": ["收盘", "close"],
        "Volume": ["成交量", "volume"],
    }
    rename_map: dict[str, str] = {}
    for target, candidates in column_candidates.items():
        for col in candidates:
            if col in work.columns:
                rename_map[col] = target
                break

    work = work.rename(columns=rename_map)
    required_cols = ["Open", "High", "Low", "Close", "Volume"]
    missing = [col for col in required_cols if col not in work.columns]
    if missing:
        raise ValueError(f"缺少K线必要字段: {missing}")

    work["Date"] = pd.to_datetime(work["日期"])
    kline_df = work.set_index("Date")[required_cols].sort_index()
    return kline_df


def plot_hs300_kline(df: pd.DataFrame, output_path: Path) -> None:
    kline_df = build_kline_frame(df)
    mpf.plot(
        kline_df,
        type="candle",
        style="yahoo",
        mav=(5, 20, 60),
        volume=True,
        title="HS300 - Last 1 Year Candlestick",
        ylabel="Index",
        ylabel_lower="Volume",
        savefig=str(output_path),
        tight_layout=True,
    )


def backtest_close_buy_open_sell(
    df: pd.DataFrame, initial_cash: float = 10_000.0
) -> tuple[float, pd.DataFrame]:
    """
    Strategy:
    - Buy at today's close
    - Sell at next trading day's open
    - Full position each time, no fees/slippage
    """
    kline_df = build_kline_frame(df)
    work = kline_df[["Open", "Close"]].copy().reset_index()
    work = work.rename(columns={"Date": "日期"})
    work = work.sort_values("日期").reset_index(drop=True)

    # Last day cannot be closed at next open, so skip it.
    work["next_open"] = work["Open"].shift(-1)
    trades = work.iloc[:-1].copy()
    trades["overnight_return"] = trades["next_open"] / trades["Close"]
    trades["equity"] = initial_cash * trades["overnight_return"].cumprod()
    return float(trades["equity"].iloc[-1]), trades


def main() -> None:
    setup_console()
    setup_pandas_display()
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"AKShare version: {ak.__version__}")
    df = get_hs300_last_year()

    print(f"\n沪深300近一年交易日数量: {len(df)}")
    print("\n最近10个交易日:")
    print(df.tail(10).to_string(index=False))

    output_path = output_dir / "hs300_last_year.csv"
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n已导出: {output_path.resolve()}")

    kline_path = output_dir / "hs300_kline.png"
    plot_hs300_kline(df, kline_path)
    print(f"已生成K线图: {kline_path.resolve()}")

    final_cash, trades_df = backtest_close_buy_open_sell(df, initial_cash=10_000)
    total_return = (final_cash / 10_000 - 1) * 100
    print("\n回测策略: 每天收盘买入, 次日开盘卖出 (满仓, 不含手续费/滑点)")
    print(f"交易次数: {len(trades_df)}")
    print(f"初始资金: 10,000.00")
    print(f"最终资金: {final_cash:,.2f}")
    print(f"区间收益率: {total_return:.2f}%")


if __name__ == "__main__":
    main()
