"""
Abstract broker interface. All brokers (paper, Alpaca, etc.) must implement this.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, Optional


OrderSide = Literal["BUY", "SELL"]


@dataclass
class Order:
    symbol: str
    side: OrderSide
    qty: float
    price: float
    order_id: str = ""
    status: str = "FILLED"


class BaseBroker(ABC):
    """Abstract broker interface."""

    @abstractmethod
    def get_account(self) -> dict:
        """Return account info: cash, equity, buying_power."""
        ...

    @abstractmethod
    def place_order(self, symbol: str, side: OrderSide, qty: float) -> Order:
        """Place a market order and return the Order."""
        ...

    @abstractmethod
    def get_positions(self) -> list[dict]:
        """Return current open positions."""
        ...

    @abstractmethod
    def get_position(self, symbol: str) -> Optional[dict]:
        """Return position for a specific symbol, or None."""
        ...

    @abstractmethod
    def close_position(self, symbol: str) -> Optional[Order]:
        """Close the entire position for a symbol."""
        ...
