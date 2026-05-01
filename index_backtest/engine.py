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
    return BacktestResult(
        symbol=symbol,
        name=name,
        trades=int(len(r)),
        initial_cash=config.initial_cash,
        final_cash=final_cash,
        total_return=total_return,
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
            }
            for x in results
        ]
    ).sort_values("total_return_pct", ascending=False)

