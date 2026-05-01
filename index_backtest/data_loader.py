from datetime import date, timedelta

import akshare as ak
import pandas as pd


def _to_sina_symbol(code: str) -> str:
    if code.startswith("399"):
        return f"sz{code}"
    return f"sh{code}"


def _normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    if "日期" not in work.columns:
        raise ValueError("missing 日期 column")

    rename_map = {
        "开盘": "Open",
        "open": "Open",
        "最高": "High",
        "high": "High",
        "最低": "Low",
        "low": "Low",
        "收盘": "Close",
        "close": "Close",
        "成交量": "Volume",
        "volume": "Volume",
    }
    work = work.rename(columns=rename_map)
    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [c for c in required if c not in work.columns]
    if missing:
        raise ValueError(f"missing required columns: {missing}")

    work["Date"] = pd.to_datetime(work["日期"])
    return work.set_index("Date")[required].sort_index()


def fetch_index_last_year(index_code: str) -> pd.DataFrame:
    end_date = date.today()
    start_date = end_date - timedelta(days=365)
    start_s = start_date.strftime("%Y%m%d")
    end_s = end_date.strftime("%Y%m%d")

    try:
        df = ak.index_zh_a_hist(
            symbol=index_code,
            period="daily",
            start_date=start_s,
            end_date=end_s,
        )
        return _normalize_ohlcv(df)
    except Exception:
        df = ak.stock_zh_index_daily(symbol=_to_sina_symbol(index_code))
        df = df.reset_index().rename(columns={"date": "日期"})
        df["日期"] = pd.to_datetime(df["日期"])
        df = df[
            (df["日期"].dt.date >= start_date) & (df["日期"].dt.date <= end_date)
        ].copy()
        return _normalize_ohlcv(df)

