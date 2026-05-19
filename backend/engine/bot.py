"""
Main trading bot engine.
Runs an async loop: fetch data → evaluate strategies → execute orders → broadcast state.
"""
import asyncio
import logging
from datetime import datetime
from typing import Callable, Awaitable, Optional

from config import settings
from data.market_data import get_ohlcv, get_bulk_prices
from strategies.base import BaseStrategy, Signal
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.macd_strategy import MACDStrategy
from strategies.vwap_strategy import VWAPStrategy
from engine.risk_manager import RiskManager
from engine.order_executor import OrderExecutor
from broker.paper import PaperBroker
from db import database as db

logger = logging.getLogger(__name__)

BroadcastFn = Callable[[dict], Awaitable[None]]


class TradingBot:
    """
    The central trading bot.
    Controls the trading loop, strategies, and state broadcasting.
    """

    def __init__(self, broadcast_fn: BroadcastFn):
        self.broadcast = broadcast_fn
        self.running = False
        self._task: Optional[asyncio.Task] = None

        # Broker & risk
        self.broker = PaperBroker()
        self.risk = RiskManager()
        self.executor = OrderExecutor(self.broker, self.risk)

        # Strategies (all enabled by default)
        self.strategies: list[BaseStrategy] = [
            MACrossoverStrategy(),
            RSIStrategy(),
            MACDStrategy(),
            VWAPStrategy(),
        ]

        # Watchlist
        self.symbols: list[str] = list(settings.default_symbols)

        # State
        self.last_signals: dict[str, Signal] = {}
        self.last_prices: dict[str, float] = {}
        self.signal_log: list[dict] = []   # Recent signals for dashboard

    # ─── Control ──────────────────────────────────────────────────────────

    def start(self):
        if self.running:
            return
        self.running = True
        self._task = asyncio.ensure_future(self._loop())
        logger.info("TradingBot started.")

    def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()
        logger.info("TradingBot stopped.")

    # ─── Main Loop ────────────────────────────────────────────────────────

    async def _loop(self):
        await db.log_event("START", "Trading bot started")
        while self.running:
            try:
                await self._tick()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Bot tick error: {e}", exc_info=True)
                await db.log_event("ERROR", str(e))
            await asyncio.sleep(settings.poll_interval_seconds)

        await db.log_event("STOP", "Trading bot stopped")

    async def _tick(self):
        """One iteration of the trading loop."""
        # 1. Fetch prices
        prices = await asyncio.get_event_loop().run_in_executor(
            None, get_bulk_prices, self.symbols
        )
        prices = {k: v for k, v in prices.items() if v is not None}
        self.last_prices = prices
        self.broker.update_prices(prices)

        # 2. Check stop-loss / take-profit exits
        await self.executor.check_exits(prices)

        # 3. Evaluate strategies for each symbol
        account = self.broker.get_account()
        if self.risk.daily_loss_breached(account):
            logger.warning("Daily loss limit breached — skipping signal evaluation")
            await self._broadcast_state(account, prices)
            return

        for symbol in self.symbols:
            if symbol not in prices:
                continue
            df = await asyncio.get_event_loop().run_in_executor(
                None, get_ohlcv, symbol, "5d", "5m"
            )
            if df.empty:
                continue

            # Run each enabled strategy; first actionable signal wins
            for strategy in self.strategies:
                if not strategy.enabled:
                    continue
                signal = strategy.generate_signal(symbol, df)
                self.last_signals[symbol] = signal

                if signal.action != "HOLD":
                    logger.info(f"Signal: {signal}")
                    await db.log_event("SIGNAL", str(signal))
                    entry = {
                        "time": datetime.utcnow().isoformat(),
                        "symbol": symbol,
                        "action": signal.action,
                        "price": signal.price,
                        "strategy": signal.strategy,
                        "confidence": signal.confidence,
                        "metadata": signal.metadata,
                    }
                    self.signal_log = ([entry] + self.signal_log)[:50]
                    await self.executor.execute_signal(signal, account)
                    account = self.broker.get_account()  # refresh after trade
                    break  # one trade per symbol per tick

        # 4. Snapshot portfolio
        account = self.broker.get_account()
        await db.insert_snapshot(
            account["cash"], account["equity"],
            account["total_value"], account["daily_pnl"]
        )

        # 5. Broadcast state to WebSocket clients
        await self._broadcast_state(account, prices)

    # ─── State ────────────────────────────────────────────────────────────

    async def _broadcast_state(self, account: dict, prices: dict):
        positions = self.broker.get_positions()
        await self.broadcast({
            "type": "state",
            "bot_running": self.running,
            "account": account,
            "positions": positions,
            "prices": prices,
            "signals": self.signal_log[:10],
            "timestamp": datetime.utcnow().isoformat(),
        })

    def get_state(self) -> dict:
        account = self.broker.get_account()
        return {
            "type": "state",
            "bot_running": self.running,
            "account": account,
            "positions": self.broker.get_positions(),
            "prices": self.last_prices,
            "signals": self.signal_log[:10],
            "timestamp": datetime.utcnow().isoformat(),
        }

    def get_strategies(self) -> list[dict]:
        return [s.to_dict() for s in self.strategies]

    def update_strategy(self, name: str, enabled: bool, params: dict = None):
        for strategy in self.strategies:
            if strategy.name == name:
                strategy.enabled = enabled
                if params:
                    strategy.params.update(params)
                break

    def get_symbols(self) -> list[str]:
        return self.symbols

    def set_symbols(self, symbols: list[str]):
        self.symbols = [s.upper().strip() for s in symbols if s.strip()]
