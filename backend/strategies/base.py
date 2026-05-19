"""
Abstract base class for all trading strategies.
Every strategy must implement the `generate_signal` method.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal
import pandas as pd


SignalType = Literal["BUY", "SELL", "HOLD"]


@dataclass
class Signal:
    action: SignalType       # BUY | SELL | HOLD
    symbol: str
    price: float
    strategy: str
    confidence: float = 1.0  # 0.0 – 1.0
    metadata: dict = field(default_factory=dict)

    def __repr__(self):
        return f"Signal({self.action} {self.symbol} @ {self.price:.2f} [{self.strategy}])"


class BaseStrategy(ABC):
    """Abstract base class for trading strategies."""

    name: str = "base"
    description: str = ""

    def __init__(self, params: dict = None):
        self.params = params or {}
        self.enabled = True

    @abstractmethod
    def generate_signal(self, symbol: str, df: pd.DataFrame) -> Signal:
        """
        Given a symbol and its OHLCV DataFrame, return a Signal.
        The DataFrame must have at minimum columns: Open, High, Low, Close, Volume.
        """
        ...

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled,
            "params": self.params,
        }
