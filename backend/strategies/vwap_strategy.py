"""
VWAP (Volume Weighted Average Price) Strategy.
BUY when price drops below VWAP (expected mean reversion upward).
SELL when price rises above VWAP by a threshold.
"""
import pandas as pd
import numpy as np
from strategies.base import BaseStrategy, Signal


class VWAPStrategy(BaseStrategy):
    name = "vwap"
    description = "VWAP reversion: BUY when price dips below VWAP, SELL when price rises above VWAP"

    def __init__(self, params: dict = None):
        defaults = {"threshold_pct": 0.005}  # 0.5% deviation to trigger
        merged = {**defaults, **(params or {})}
        super().__init__(merged)

    @staticmethod
    def _calculate_vwap(df: pd.DataFrame) -> pd.Series:
        """Cumulative VWAP within the current session."""
        tp = (df["High"] + df["Low"] + df["Close"]) / 3
        vwap = (tp * df["Volume"]).cumsum() / df["Volume"].cumsum()
        return vwap

    def generate_signal(self, symbol: str, df: pd.DataFrame) -> Signal:
        if len(df) < 10:
            return Signal("HOLD", symbol, float(df["Close"].iloc[-1]), self.name,
                          metadata={"reason": "not enough data"})

        df = df.copy()
        df["vwap"] = self._calculate_vwap(df)

        price = float(df["Close"].iloc[-1])
        vwap = float(df["vwap"].iloc[-1])
        threshold = self.params["threshold_pct"]

        deviation = (price - vwap) / vwap
        meta = {
            "vwap": round(vwap, 4),
            "deviation_pct": round(deviation * 100, 3),
        }

        if deviation < -threshold:
            return Signal("BUY", symbol, price, self.name,
                          confidence=min(0.9, abs(deviation) / threshold * 0.5),
                          metadata=meta)
        elif deviation > threshold:
            return Signal("SELL", symbol, price, self.name,
                          confidence=min(0.9, deviation / threshold * 0.5),
                          metadata=meta)

        return Signal("HOLD", symbol, price, self.name, metadata=meta)
