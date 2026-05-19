"""
Order executor — bridges the strategy signals with the broker.
Handles stop-loss / take-profit exits and logs all trades.
"""
import logging
from typing import Optional
from broker.base import BaseBroker, Order
from engine.risk_manager import RiskManager
from db import database as db
from strategies.base import Signal

logger = logging.getLogger(__name__)


class OrderExecutor:
    def __init__(self, broker: BaseBroker, risk_manager: RiskManager):
        self.broker = broker
        self.risk = risk_manager

    async def execute_signal(self, signal: Signal, account: dict) -> Optional[Order]:
        """Execute a buy/sell signal after risk checks."""
        if signal.action == "HOLD":
            return None

        positions = self.broker.get_positions()

        if signal.action == "BUY":
            if not self.risk.can_open_position(signal.symbol, positions):
                logger.info(f"Skipping BUY {signal.symbol}: max positions reached or already open")
                return None
            if self.risk.daily_loss_breached(account):
                logger.warning("Daily loss limit hit — no new BUY orders")
                return None
            qty = self.risk.calculate_qty(signal.price, account["total_value"])
            if qty <= 0:
                return None
            try:
                order = self.broker.place_order(signal.symbol, "BUY", qty)
                await db.insert_trade(signal.symbol, "BUY", qty, signal.price, signal.strategy)
                logger.info(f"Executed: BUY {qty} {signal.symbol} @ {signal.price}")
                return order
            except Exception as e:
                logger.error(f"BUY order failed for {signal.symbol}: {e}")
                return None

        elif signal.action == "SELL":
            pos = self.broker.get_position(signal.symbol)
            if pos is None:
                logger.info(f"SELL signal for {signal.symbol} but no position — skipping")
                return None
            try:
                order = self.broker.close_position(signal.symbol)
                pnl = (signal.price - pos["avg_price"]) * pos["qty"]
                await db.insert_trade(signal.symbol, "SELL", pos["qty"], signal.price, signal.strategy, pnl)
                logger.info(f"Executed: SELL {pos['qty']} {signal.symbol} @ {signal.price} | PnL: ${pnl:.2f}")
                return order
            except Exception as e:
                logger.error(f"SELL order failed for {signal.symbol}: {e}")
                return None

    async def check_exits(self, prices: dict[str, float]) -> list[Order]:
        """Check all open positions for stop-loss or take-profit exits."""
        filled = []
        for sym, price in prices.items():
            pos = self.broker.get_position(sym)
            if pos is None:
                continue
            exited = False
            reason = ""
            if self.risk.should_stop_loss(sym, price, pos):
                reason = "stop_loss"
                exited = True
            elif self.risk.should_take_profit(sym, price, pos):
                reason = "take_profit"
                exited = True

            if exited:
                try:
                    order = self.broker.close_position(sym)
                    pnl = (price - pos["avg_price"]) * pos["qty"]
                    await db.insert_trade(sym, "SELL", pos["qty"], price, reason, pnl)
                    logger.info(f"Exit [{reason}]: SELL {pos['qty']} {sym} @ {price} | PnL: ${pnl:.2f}")
                    filled.append(order)
                except Exception as e:
                    logger.error(f"Exit order failed for {sym}: {e}")
        return filled
