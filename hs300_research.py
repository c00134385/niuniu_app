import sys
from datetime import date, timedelta
from pathlib import Path

import akshare as ak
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


def main() -> None:
    setup_console()
    setup_pandas_display()

    print(f"AKShare version: {ak.__version__}")
    df = get_hs300_last_year()

    print(f"\n沪深300近一年交易日数量: {len(df)}")
    print("\n最近10个交易日:")
    print(df.tail(10).to_string(index=False))

    output_path = Path("hs300_last_year.csv")
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n已导出: {output_path.resolve()}")


if __name__ == "__main__":
    main()
