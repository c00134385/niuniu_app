import akshare as ak
import pandas as pd
import sys
from datetime import date, timedelta


def setup_console() -> None:
    """Use UTF-8 output to avoid garbled Chinese on Windows terminal."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, OSError):
                pass


def setup_pandas_display() -> None:
    """Make DataFrame printout stable and readable in terminal."""
    pd.set_option("display.unicode.east_asian_width", True)
    pd.set_option("display.unicode.ambiguous_as_wide", True)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")


def print_df(title: str, df: pd.DataFrame) -> None:
    print(f"\n{title}")
    print(df.to_string(index=False))


setup_console()
setup_pandas_display()
print(f"AKShare version: {ak.__version__}")

# 沪深300指数代码: 000300
end_date = date.today()
start_date = end_date - timedelta(days=365)

try:
    hs300_df = ak.index_zh_a_hist(
        symbol="000300",
        period="daily",
        start_date=start_date.strftime("%Y%m%d"),
        end_date=end_date.strftime("%Y%m%d"),
    )
except Exception as e:
    print(f"\n东财源获取失败，切换新浪源: {e}")
    hs300_df = ak.stock_zh_index_daily(symbol="sh000300")
    hs300_df = hs300_df.reset_index().rename(columns={"date": "日期"})
    hs300_df["日期"] = pd.to_datetime(hs300_df["日期"])
    hs300_df = hs300_df[
        (hs300_df["日期"].dt.date >= start_date) & (hs300_df["日期"].dt.date <= end_date)
    ]
    hs300_df = hs300_df.rename(
        columns={
            "open": "开盘",
            "high": "最高",
            "low": "最低",
            "close": "收盘",
            "volume": "成交量",
        }
    )
    hs300_df["日期"] = hs300_df["日期"].dt.strftime("%Y-%m-%d")

print(f"\n沪深300近一年区间: {start_date} ~ {end_date}")
print(f"总交易日数量: {len(hs300_df)}")
print_df("最近5个交易日", hs300_df.tail(5))