from dataclasses import dataclass


@dataclass(frozen=True)
class BacktestConfig:
    initial_cash: float = 10_000.0
    fee_rate: float = 0.0
    slippage_rate: float = 0.0


@dataclass(frozen=True)
class BacktestResult:
    symbol: str
    name: str
    trades: int
    initial_cash: float
    final_cash: float
    total_return: float
    buy_and_hold_final_cash: float
    buy_and_hold_return: float

