"""
Risk Manager.
Enforces position sizing, daily loss limits, and stop-loss/take-profit rules.
"""
import logging
from typing import Optional
from config import settings

logger = logging.getLogger(__name__)


class RiskManager:
    def __init__(self):
        self.max_daily_loss_pct = settings.max_daily_loss_pct
        self.max_position_size_pct = settings.max_position_size_pct
        self.stop_loss_pct = settings.default_stop_loss_pct
        self.take_profit_pct = settings.default_take_profit_pct
        self.max_open_positions = settings.max_open_positions
        self.starting_value: Optional[float] = None

    def update_params(self, params: dict):
        """Update risk params from the UI."""
        if "max_daily_loss_pct" in params:
            self.max_daily_loss_pct = params["max_daily_loss_pct"]
        if "max_position_size_pct" in params:
            self.max_position_size_pct = params["max_position_size_pct"]
        if "stop_loss_pct" in params:
            self.stop_loss_pct = params["stop_loss_pct"]
        if "take_profit_pct" in params:
            self.take_profit_pct = params["take_profit_pct"]
        if "max_open_positions" in params:
            self.max_open_positions = int(params["max_open_positions"])

    def to_dict(self) -> dict:
        return {
            "max_daily_loss_pct": self.max_daily_loss_pct,
            "max_position_size_pct": self.max_position_size_pct,
            "stop_loss_pct": self.stop_loss_pct,
            "take_profit_pct": self.take_profit_pct,
            "max_open_positions": self.max_open_positions,
        }

    def calculate_qty(self, price: float, total_value: float) -> float:
        """Calculate the number of shares to buy based on position sizing."""
        max_dollars = total_value * self.max_position_size_pct
        qty = max_dollars / price
        return round(qty, 4)

    def daily_loss_breached(self, account: dict) -> bool:
        """Return True if the daily P&L loss exceeds the limit."""
        if self.starting_value is None:
            self.starting_value = account.get("total_value", settings.starting_capital)
            return False
        current_value = account.get("total_value", self.starting_value)
        loss_pct = (self.starting_value - current_value) / self.starting_value
        if loss_pct >= self.max_daily_loss_pct:
            logger.warning(f"Daily loss limit breached: {loss_pct:.2%} >= {self.max_daily_loss_pct:.2%}")
            return True
        return False

    def should_stop_loss(self, symbol: str, current_price: float, position: dict) -> bool:
        """Return True if current price has fallen below the stop-loss threshold."""
        if position is None:
            return False
        avg_price = position["avg_price"]
        loss_pct = (avg_price - current_price) / avg_price
        return loss_pct >= self.stop_loss_pct

    def should_take_profit(self, symbol: str, current_price: float, position: dict) -> bool:
        """Return True if current price has risen above the take-profit threshold."""
        if position is None:
            return False
        avg_price = position["avg_price"]
        gain_pct = (current_price - avg_price) / avg_price
        return gain_pct >= self.take_profit_pct

    def can_open_position(self, symbol: str, open_positions: list[dict]) -> bool:
        """Return True if we haven't exceeded the max open positions."""
        if len(open_positions) >= self.max_open_positions:
            return False
        symbols = [p["symbol"] for p in open_positions]
        if symbol in symbols:
            return False  # Already have a position in this symbol
        return True

    def reset_day(self, current_value: float):
        """Reset daily tracking (call at start of each trading day)."""
        self.starting_value = current_value
        logger.info(f"Risk manager day reset. Starting value: ${current_value:,.2f}")
