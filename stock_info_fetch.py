import sys
from datetime import datetime, timedelta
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
    pd.set_option("display.width", 220)


def market_prefixed_symbol(code: str) -> str:
    if code.startswith(("5", "6", "9")):
        return f"sh{code}"
    return f"sz{code}"


def safe_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def fetch_recent_kline(code: str, days: int = 20) -> tuple[pd.DataFrame | None, str | None]:
    end_date = datetime.today().date()
    start_date = end_date - timedelta(days=days * 3)

    df, err = safe_call(
        ak.stock_zh_a_hist,
        symbol=code,
        period="daily",
        start_date=start_date.strftime("%Y%m%d"),
        end_date=end_date.strftime("%Y%m%d"),
        adjust="",
    )
    if err is None and df is not None and not df.empty:
        cols = ["日期", "开盘", "最高", "最低", "收盘", "成交量", "成交额", "振幅", "涨跌幅"]
        cols = [c for c in cols if c in df.columns]
        return df[cols].tail(days), None

    # Fallback: 腾讯日线
    tx_symbol = market_prefixed_symbol(code)
    df2, err2 = safe_call(ak.stock_zh_a_hist_tx, symbol=tx_symbol, start_date=start_date.strftime("%Y%m%d"), end_date=end_date.strftime("%Y%m%d"))
    if err2 is None and df2 is not None and not df2.empty:
        df2 = df2.reset_index().rename(columns={"date": "日期", "open": "开盘", "high": "最高", "low": "最低", "close": "收盘", "amount": "成交量"})
        cols = ["日期", "开盘", "最高", "最低", "收盘", "成交量"]
        cols = [c for c in cols if c in df2.columns]
        return df2[cols].tail(days), None
    return None, f"K线数据不可用: {err or err2}"


def fetch_latest_tick_trades(code: str) -> tuple[pd.DataFrame | None, str | None]:
    """
    最近一个交易日逐笔成交（腾讯源，AKShare 接口）。
    该接口在部分股票/时段可能无数据，调用方需容错。
    """
    symbol = market_prefixed_symbol(code)
    df, err = safe_call(ak.stock_zh_a_tick_tx_js, symbol=symbol)
    if err or df is None:
        return None, f"逐笔成交不可用: {err}"
    if df.empty:
        return None, "逐笔成交数据为空"

    # Normalize column names to avoid downstream display issues.
    rename_map = {
        "成交时间": "time",
        "成交价格": "price",
        "价格变动": "price_change",
        "成交量": "volume",
        "成交金额": "amount",
        "性质": "side",
    }
    for old, new in rename_map.items():
        if old in df.columns:
            df = df.rename(columns={old: new})
    keep_cols = [c for c in ["time", "price", "price_change", "volume", "amount", "side"] if c in df.columns]
    return df[keep_cols], None


def to_text_table(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False)
    except Exception:  # noqa: BLE001
        return df.to_string(index=False)


def main() -> None:
    setup_console()
    setup_pandas_display()

    code = (sys.argv[1].strip() if len(sys.argv) > 1 else "600519")
    if not (len(code) == 6 and code.isdigit()):
        raise ValueError("股票代码格式错误，请传入 6 位数字代码，例如: 600519")

    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = output_dir / f"stock_trade_report_{code}_{datetime.now().strftime('%Y%m%d')}.md"
    lines: list[str] = [f"# 个股交易数据报告 - {code}", ""]

    kline_df, kline_err = fetch_recent_kline(code, days=20)
    lines.append("## 1) 最近20个交易日数据")
    if kline_err:
        lines.append(f"- 获取失败: `{kline_err}`")
    else:
        lines.append(to_text_table(kline_df))
        csv_path = output_dir / f"stock_kline_{code}_20d.csv"
        kline_df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        lines.append(f"\n- K线CSV已导出: `{csv_path}`")
    lines.append("")

    tick_df, tick_err = fetch_latest_tick_trades(code)
    lines.append("## 2) 最近一个交易日逐笔成交（如有）")
    if tick_err:
        lines.append(f"- 获取失败: `{tick_err}`")
    else:
        lines.append(f"- 逐笔笔数: `{len(tick_df)}`")
        lines.append("- 以下展示最后50笔:")
        lines.append(to_text_table(tick_df.tail(50)))
        tick_csv_path = output_dir / f"stock_tick_{code}_latest.csv"
        tick_df.to_csv(tick_csv_path, index=False, encoding="utf-8-sig")
        lines.append(f"\n- 逐笔CSV已导出: `{tick_csv_path}`")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    print("报告已生成:")
    print(report_path.resolve())


if __name__ == "__main__":
    main()

