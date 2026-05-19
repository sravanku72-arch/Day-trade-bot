"""
MACD (Moving Average Convergence Divergence) Strategy.
BUY when MACD line crosses above Signal line.
SELL when MACD line crosses below Signal line.
"""
import pandas as pd
import ta
from strategies.base import BaseStrategy, Signal


class MACDStrategy(BaseStrategy):
    name = "macd"
    description = "MACD crossover: BUY when MACD > Signal line, SELL when MACD < Signal line"

    def __init__(self, params: dict = None):
        defaults = {"fast": 12, "slow": 26, "signal": 9}
        merged = {**defaults, **(params or {})}
        super().__init__(merged)

    def generate_signal(self, symbol: str, df: pd.DataFrame) -> Signal:
        price = float(df["Close"].iloc[-1])

        if len(df) < self.params["slow"] + self.params["signal"] + 2:
            return Signal("HOLD", symbol, price, self.name, metadata={"reason": "not enough data"})

        df = df.copy()
        macd_indicator = ta.trend.MACD(
            df["Close"],
            window_fast=self.params["fast"],
            window_slow=self.params["slow"],
            window_sign=self.params["signal"],
        )
        df["macd"] = macd_indicator.macd()
        df["macd_signal"] = macd_indicator.macd_signal()
        df["macd_diff"] = macd_indicator.macd_diff()

        prev_macd = df["macd"].iloc[-2]
        prev_sig = df["macd_signal"].iloc[-2]
        curr_macd = df["macd"].iloc[-1]
        curr_sig = df["macd_signal"].iloc[-1]

        if pd.isna(curr_macd) or pd.isna(curr_sig):
            return Signal("HOLD", symbol, price, self.name)

        meta = {
            "macd": round(curr_macd, 4),
            "signal": round(curr_sig, 4),
            "histogram": round(df["macd_diff"].iloc[-1], 4),
        }

        if prev_macd <= prev_sig and curr_macd > curr_sig:
            return Signal("BUY", symbol, price, self.name, confidence=0.75, metadata=meta)
        elif prev_macd >= prev_sig and curr_macd < curr_sig:
            return Signal("SELL", symbol, price, self.name, confidence=0.75, metadata=meta)

        return Signal("HOLD", symbol, price, self.name, metadata=meta)
