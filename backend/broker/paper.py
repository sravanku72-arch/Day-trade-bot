"""
Paper (simulated) broker.
Simulates order fills at the last known price with no slippage.
Maintains an in-memory account state — no external API needed.
"""
import uuid
import logging
from typing import Optional
from datetime import datetime
from broker.base import BaseBroker, Order, OrderSide
from config import settings

logger = logging.getLogger(__name__)


class PaperBroker(BaseBroker):
    """Fully simulated broker for paper trading."""

    def __init__(self):
        self.cash = settings.starting_capital
        self.start_cash = settings.starting_capital
        self.positions: dict[str, dict] = {}  # symbol -> {qty, avg_price, cost_basis}
        self.orders: list[Order] = []
        self._prices: dict[str, float] = {}   # latest prices injected by the bot

    def update_prices(self, prices: dict[str, float]):
        """Called by the bot engine each tick with the latest prices."""
        self._prices.update(prices)

    def _get_price(self, symbol: str) -> float:
        price = self._prices.get(symbol)
        if price is None:
            raise ValueError(f"No price available for {symbol}")
        return price

    # ──────────────────────────────────────────────────────────────────────
    def get_account(self) -> dict:
        equity = sum(
            pos["qty"] * self._prices.get(sym, pos["avg_price"])
            for sym, pos in self.positions.items()
        )
        total = self.cash + equity
        daily_pnl = total - self.start_cash
        return {
            "cash": round(self.cash, 2),
            "equity": round(equity, 2),
            "total_value": round(total, 2),
            "daily_pnl": round(daily_pnl, 2),
            "daily_pnl_pct": round((daily_pnl / self.start_cash) * 100, 3),
            "buying_power": round(self.cash, 2),
        }

    def place_order(self, symbol: str, side: OrderSide, qty: float) -> Order:
        price = self._get_price(symbol)
        cost = price * qty

        if side == "BUY":
            if cost > self.cash:
                qty = self.cash / price  # reduce to what we can afford
                cost = price * qty
            if qty <= 0:
                raise ValueError("Insufficient cash to buy")
            self.cash -= cost
            if symbol in self.positions:
                pos = self.positions[symbol]
                total_qty = pos["qty"] + qty
                pos["avg_price"] = (pos["cost_basis"] + cost) / total_qty
                pos["qty"] = total_qty
                pos["cost_basis"] += cost
            else:
                self.positions[symbol] = {
                    "qty": qty,
                    "avg_price": price,
                    "cost_basis": cost,
                    "symbol": symbol,
                }

        elif side == "SELL":
            if symbol not in self.positions:
                raise ValueError(f"No position in {symbol} to sell")
            pos = self.positions[symbol]
            sell_qty = min(qty, pos["qty"])
            revenue = price * sell_qty
            self.cash += revenue
            pos["qty"] -= sell_qty
            if pos["qty"] <= 0.0001:
                del self.positions[symbol]

        order = Order(
            symbol=symbol,
            side=side,
            qty=round(qty, 4),
            price=round(price, 4),
            order_id=str(uuid.uuid4())[:8],
            status="FILLED",
        )
        self.orders.append(order)
        logger.info(f"[Paper] {side} {qty:.4f} {symbol} @ {price:.2f}")
        return order

    def get_positions(self) -> list[dict]:
        result = []
        for sym, pos in self.positions.items():
            current_price = self._prices.get(sym, pos["avg_price"])
            pnl = (current_price - pos["avg_price"]) * pos["qty"]
            pnl_pct = ((current_price - pos["avg_price"]) / pos["avg_price"]) * 100
            result.append({
                "symbol": sym,
                "qty": round(pos["qty"], 4),
                "avg_price": round(pos["avg_price"], 4),
                "current_price": round(current_price, 4),
                "market_value": round(current_price * pos["qty"], 2),
                "unrealized_pnl": round(pnl, 2),
                "unrealized_pnl_pct": round(pnl_pct, 3),
            })
        return result

    def get_position(self, symbol: str) -> Optional[dict]:
        pos = self.positions.get(symbol)
        if pos is None:
            return None
        current_price = self._prices.get(symbol, pos["avg_price"])
        return {
            "symbol": symbol,
            "qty": pos["qty"],
            "avg_price": pos["avg_price"],
            "current_price": current_price,
        }

    def close_position(self, symbol: str) -> Optional[Order]:
        pos = self.positions.get(symbol)
        if pos is None:
            return None
        return self.place_order(symbol, "SELL", pos["qty"])
