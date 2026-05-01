import pandas as pd

from index_backtest.models import BacktestConfig


class CloseBuyOpenSellStrategy:
    name = "close_buy_open_sell"

    def returns(self, ohlcv: pd.DataFrame, config: BacktestConfig) -> pd.Series:
        """Daily gross multiplier: next open / today close, with cost."""
        gross = ohlcv["Open"].shift(-1) / ohlcv["Close"]
        cost = 1.0 - (2 * config.fee_rate + 2 * config.slippage_rate)
        return (gross * cost).dropna()

