"""
Moving Average Crossover Strategy.
Generates BUY when short EMA crosses above long EMA,
SELL when short EMA crosses below long EMA.
"""
import pandas as pd
from strategies.base import BaseStrategy, Signal


class MACrossoverStrategy(BaseStrategy):
    name = "ma_crossover"
    description = "EMA crossover: BUY when fast EMA > slow EMA, SELL when fast EMA < slow EMA"

    def __init__(self, params: dict = None):
        defaults = {"fast_period": 9, "slow_period": 21}
        merged = {**defaults, **(params or {})}
        super().__init__(merged)

    def generate_signal(self, symbol: str, df: pd.DataFrame) -> Signal:
        fast = self.params["fast_period"]
        slow = self.params["slow_period"]
        price = float(df["Close"].iloc[-1])

        if len(df) < slow + 2:
            return Signal("HOLD", symbol, price, self.name, metadata={"reason": "not enough data"})

        df = df.copy()
        df["ema_fast"] = df["Close"].ewm(span=fast, adjust=False).mean()
        df["ema_slow"] = df["Close"].ewm(span=slow, adjust=False).mean()

        prev_fast = df["ema_fast"].iloc[-2]
        prev_slow = df["ema_slow"].iloc[-2]
        curr_fast = df["ema_fast"].iloc[-1]
        curr_slow = df["ema_slow"].iloc[-1]

        meta = {
            "ema_fast": round(curr_fast, 4),
            "ema_slow": round(curr_slow, 4),
        }

        # Crossover detection
        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return Signal("BUY", symbol, price, self.name, confidence=0.8, metadata=meta)
        elif prev_fast >= prev_slow and curr_fast < curr_slow:
            return Signal("SELL", symbol, price, self.name, confidence=0.8, metadata=meta)

        return Signal("HOLD", symbol, price, self.name, metadata=meta)
