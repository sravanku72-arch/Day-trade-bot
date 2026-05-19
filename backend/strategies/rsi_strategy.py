"""
RSI (Relative Strength Index) Strategy.
BUY when RSI crosses above oversold threshold (default 30).
SELL when RSI crosses below overbought threshold (default 70).
"""
import pandas as pd
import ta
from strategies.base import BaseStrategy, Signal


class RSIStrategy(BaseStrategy):
    name = "rsi"
    description = "RSI mean reversion: BUY on oversold (<30), SELL on overbought (>70)"

    def __init__(self, params: dict = None):
        defaults = {"period": 14, "oversold": 30, "overbought": 70}
        merged = {**defaults, **(params or {})}
        super().__init__(merged)

    def generate_signal(self, symbol: str, df: pd.DataFrame) -> Signal:
        period = self.params["period"]
        oversold = self.params["oversold"]
        overbought = self.params["overbought"]
        price = float(df["Close"].iloc[-1])

        if len(df) < period + 2:
            return Signal("HOLD", symbol, price, self.name, metadata={"reason": "not enough data"})

        df = df.copy()
        df["rsi"] = ta.momentum.RSIIndicator(df["Close"], window=period).rsi()

        rsi_prev = df["rsi"].iloc[-2]
        rsi_curr = df["rsi"].iloc[-1]

        if pd.isna(rsi_curr):
            return Signal("HOLD", symbol, price, self.name)

        meta = {"rsi": round(rsi_curr, 2)}

        if rsi_prev >= oversold and rsi_curr < oversold:
            return Signal("BUY", symbol, price, self.name, confidence=0.85, metadata=meta)
        elif rsi_prev <= overbought and rsi_curr > overbought:
            return Signal("SELL", symbol, price, self.name, confidence=0.85, metadata=meta)

        return Signal("HOLD", symbol, price, self.name, metadata=meta)
