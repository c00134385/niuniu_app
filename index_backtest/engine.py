import pandas as pd

from index_backtest.models import BacktestConfig, BacktestResult


def run_backtest(
    symbol: str,
    name: str,
    ohlcv: pd.DataFrame,
    strategy,
    config: BacktestConfig,
) -> BacktestResult:
    r = strategy.returns(ohlcv, config)
    equity = config.initial_cash * r.cumprod()
    final_cash = float(equity.iloc[-1]) if not equity.empty else config.initial_cash
    total_return = final_cash / config.initial_cash - 1.0
    buy_and_hold_final_cash = config.initial_cash
    buy_and_hold_return = 0.0
    if not ohlcv.empty:
        first_close = float(ohlcv["Close"].iloc[0])
        last_close = float(ohlcv["Close"].iloc[-1])
        if first_close > 0:
            buy_and_hold_final_cash = config.initial_cash * (last_close / first_close)
            buy_and_hold_return = buy_and_hold_final_cash / config.initial_cash - 1.0
    return BacktestResult(
        symbol=symbol,
        name=name,
        trades=int(len(r)),
        initial_cash=config.initial_cash,
        final_cash=final_cash,
        total_return=total_return,
        buy_and_hold_final_cash=buy_and_hold_final_cash,
        buy_and_hold_return=buy_and_hold_return,
    )


def to_dataframe(results: list[BacktestResult]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "symbol": x.symbol,
                "name": x.name,
                "trades": x.trades,
                "initial_cash": x.initial_cash,
                "final_cash": x.final_cash,
                "total_return_pct": x.total_return * 100,
                "buy_hold_final_cash": x.buy_and_hold_final_cash,
                "buy_hold_return_pct": x.buy_and_hold_return * 100,
            }
            for x in results
        ]
    ).sort_values("total_return_pct", ascending=False)

