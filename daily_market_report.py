import sys
from datetime import datetime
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
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")


def safe_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def fetch_core_index_snapshot() -> tuple[pd.DataFrame | None, str | None]:
    """Core index snapshot table: 指数 / 收盘点位 / 涨跌幅 / 成交额."""
    df, err = safe_call(ak.stock_zh_index_spot_sina)
    if err or df is None:
        return None, err
    code_map = {
        "sh000001": "上证指数",
        "sz399001": "深证成指",
        "sz399006": "创业板指",
        "sh000300": "沪深300",
        "sh000688": "科创50",
    }
    pick = df[df["代码"].isin(code_map.keys())].copy()
    if pick.empty:
        return None, "未找到核心指数数据"
    pick["指数"] = pick["代码"].map(code_map)
    pick["收盘点位"] = pd.to_numeric(pick.get("最新价"), errors="coerce")
    pct = pd.to_numeric(pick.get("涨跌幅"), errors="coerce")
    pick["涨跌幅"] = pct.map(lambda x: f"{x:+.2f}%" if pd.notna(x) else "--")

    # 成交额换算为“亿”并格式化；缺失时显示 "--"
    amount = pd.to_numeric(pick.get("成交额"), errors="coerce")
    amount_yi = amount / 100000000
    pick["成交额"] = amount_yi.map(lambda x: f"{x:.0f}亿" if pd.notna(x) else "--")

    pick = pick[["指数", "收盘点位", "涨跌幅", "成交额"]]
    order = ["上证指数", "深证成指", "创业板指", "沪深300", "科创50"]
    pick["__order"] = pick["指数"].apply(lambda x: order.index(x) if x in order else 999)
    pick = pick.sort_values("__order").drop(columns=["__order"]).reset_index(drop=True)
    return pick, None


def fetch_hot_industries(top_n: int = 10) -> tuple[pd.DataFrame | None, str | None]:
    df, err = safe_call(ak.stock_board_industry_name_em)
    if err or df is None:
        return None, err
    work = df.copy()
    if "涨跌幅" not in work.columns:
        return None, "行业板块数据缺少涨跌幅字段"
    work["涨跌幅"] = pd.to_numeric(work["涨跌幅"], errors="coerce")
    work = work.sort_values("涨跌幅", ascending=False).head(top_n)
    cols = ["板块名称", "最新价", "涨跌幅", "总市值", "上涨家数", "下跌家数", "领涨股票", "领涨股票-涨跌幅"]
    cols = [c for c in cols if c in work.columns]
    return work[cols], None


def fetch_hot_concepts(top_n: int = 10) -> tuple[pd.DataFrame | None, str | None]:
    df, err = safe_call(ak.stock_board_concept_name_em)
    if err or df is None:
        return None, err
    work = df.copy()
    if "涨跌幅" not in work.columns:
        return None, "概念板块数据缺少涨跌幅字段"
    work["涨跌幅"] = pd.to_numeric(work["涨跌幅"], errors="coerce")
    work = work.sort_values("涨跌幅", ascending=False).head(top_n)
    cols = ["板块名称", "最新价", "涨跌幅", "总市值", "上涨家数", "下跌家数", "领涨股票", "领涨股票-涨跌幅"]
    cols = [c for c in cols if c in work.columns]
    return work[cols], None


def fetch_market_sentiment() -> tuple[dict[str, float | int | str], str | None]:
    """
    Sentiment proxies:
    - 全市场上涨/下跌家数
    - 涨停/跌停家数（近似按涨跌幅阈值）
    """
    spot_df, err = safe_call(ak.stock_zh_a_spot_em)
    if err or spot_df is None:
        return {}, err
    work = spot_df.copy()
    work["涨跌幅"] = pd.to_numeric(work["涨跌幅"], errors="coerce")
    up_count = int((work["涨跌幅"] > 0).sum())
    down_count = int((work["涨跌幅"] < 0).sum())
    flat_count = int((work["涨跌幅"] == 0).sum())
    limit_up_count = int((work["涨跌幅"] >= 9.8).sum())
    limit_down_count = int((work["涨跌幅"] <= -9.8).sum())
    ratio = up_count / down_count if down_count > 0 else float("inf")
    return {
        "上涨家数": up_count,
        "下跌家数": down_count,
        "平盘家数": flat_count,
        "涨停近似家数": limit_up_count,
        "跌停近似家数": limit_down_count,
        "涨跌家数比": ratio,
    }, None


def fetch_northbound_flow() -> tuple[pd.DataFrame | None, str | None]:
    """
    北向资金净流入（东方财富接口，通常含日期与净流入额）。
    """
    candidates = [
        "stock_hsgt_north_net_flow_in_em",
        "stock_hsgt_fund_flow_summary_em",
        "stock_hsgt_hist_em",
    ]
    df = None
    err = None
    for fn_name in candidates:
        fn = getattr(ak, fn_name, None)
        if fn is None:
            continue
        df, err = safe_call(fn)
        if err is None and df is not None:
            break
    if err or df is None:
        return None, f"北向资金接口不可用: {err}"
    if df.empty:
        return None, "北向资金数据为空"
    latest = df.tail(5).copy()
    return latest, None


def df_to_markdown_or_text(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False)
    except Exception:  # noqa: BLE001
        return df.to_string(index=False)


def main() -> None:
    setup_console()
    setup_pandas_display()
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now()
    date_tag = now.strftime("%Y%m%d")
    report_path = output_dir / f"daily_market_report_{date_tag}.md"

    lines: list[str] = []
    lines.append(f"# 每日市场复盘报告 ({now.strftime('%Y-%m-%d %H:%M:%S')})")
    lines.append("")
    lines.append(f"- AKShare 版本: `{ak.__version__}`")
    lines.append("- 说明: 本脚本用于每日收盘后手动执行，聚合核心数据、板块热点、资金与情绪。")
    lines.append("")

    core_df, core_err = fetch_core_index_snapshot()
    lines.append("## 1) 核心指数快照")
    if core_err:
        lines.append(f"- 获取失败: `{core_err}`")
    else:
        lines.append(df_to_markdown_or_text(core_df))
    lines.append("")

    ind_df, ind_err = fetch_hot_industries(top_n=10)
    lines.append("## 2) 行业板块热点 (Top10 by 涨跌幅)")
    if ind_err:
        lines.append(f"- 获取失败: `{ind_err}`")
    else:
        lines.append(df_to_markdown_or_text(ind_df))
    lines.append("")

    concept_df, concept_err = fetch_hot_concepts(top_n=10)
    lines.append("## 3) 概念板块热点 (Top10 by 涨跌幅)")
    if concept_err:
        lines.append(f"- 获取失败: `{concept_err}`")
    else:
        lines.append(df_to_markdown_or_text(concept_df))
    lines.append("")

    sentiment, senti_err = fetch_market_sentiment()
    lines.append("## 4) 市场情绪")
    if senti_err:
        lines.append(f"- 获取失败: `{senti_err}`")
    else:
        for k, v in sentiment.items():
            if isinstance(v, float):
                lines.append(f"- {k}: {v:.2f}")
            else:
                lines.append(f"- {k}: {v}")
    lines.append("")

    north_df, north_err = fetch_northbound_flow()
    lines.append("## 5) 北向资金近5条")
    if north_err:
        lines.append(f"- 获取失败: `{north_err}`")
    else:
        lines.append(df_to_markdown_or_text(north_df))
    lines.append("")

    report_text = "\n".join(lines)
    report_path.write_text(report_text, encoding="utf-8")

    print("每日市场复盘报告已生成:")
    print(report_path.resolve())


if __name__ == "__main__":
    main()

