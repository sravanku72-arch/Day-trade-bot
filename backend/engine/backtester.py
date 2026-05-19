"""
Simple event-driven backtester.
Runs a strategy over historical OHLCV data and returns performance metrics.
"""
import pandas as pd
import numpy as np
from datetime import datetime
from data.historical import get_historical
from strategies.base import BaseStrategy, Signal
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.macd_strategy import MACDStrategy
from strategies.vwap_strategy import VWAPStrategy
from config import settings

STRATEGY_MAP = {
    "ma_crossover": MACrossoverStrategy,
    "rsi": RSIStrategy,
    "macd": MACDStrategy,
    "vwap": VWAPStrategy,
}


def run_backtest(
    symbol: str,
    strategy_name: str,
    start: str,
    end: str,
    starting_capital: float = None,
    strategy_params: dict = None,
) -> dict:
    """
    Run a strategy backtest and return performance metrics + trade list.
    """
    capital = starting_capital or settings.starting_capital
    df = get_historical(symbol, start, end, interval="1d")

    if df.empty:
        return {"error": f"No historical data for {symbol} between {start} and {end}"}

    StrategyClass = STRATEGY_MAP.get(strategy_name)
    if StrategyClass is None:
        return {"error": f"Unknown strategy: {strategy_name}"}

    strategy: BaseStrategy = StrategyClass(params=strategy_params)

    cash = capital
    position = 0.0  # shares held
    entry_price = 0.0
    trades = []
    equity_curve = []

    for i in range(1, len(df)):
        window = df.iloc[: i + 1]
        price = float(df["Close"].iloc[i])
        signal: Signal = strategy.generate_signal(symbol, window)

        if signal.action == "BUY" and position == 0 and cash > 0:
            position = cash / price
            entry_price = price
            cash = 0.0
            trades.append({
                "date": str(df.index[i].date()),
                "action": "BUY",
                "price": round(price, 4),
                "qty": round(position, 4),
                "pnl": 0,
            })

        elif signal.action == "SELL" and position > 0:
            revenue = position * price
            pnl = (price - entry_price) * position
            cash = revenue
            trades.append({
                "date": str(df.index[i].date()),
                "action": "SELL",
                "price": round(price, 4),
                "qty": round(position, 4),
                "pnl": round(pnl, 2),
            })
            position = 0.0
            entry_price = 0.0

        total = cash + position * price
        equity_curve.append({
            "date": str(df.index[i].date()),
            "value": round(total, 2),
        })

    # Final liquidation
    final_price = float(df["Close"].iloc[-1])
    final_value = cash + position * final_price

    # Metrics
    total_return = (final_value - capital) / capital * 100
    num_trades = len([t for t in trades if t["action"] == "SELL"])
    wins = [t for t in trades if t["action"] == "SELL" and t["pnl"] > 0]
    losses = [t for t in trades if t["action"] == "SELL" and t["pnl"] <= 0]
    win_rate = len(wins) / num_trades * 100 if num_trades > 0 else 0
    avg_win = np.mean([t["pnl"] for t in wins]) if wins else 0
    avg_loss = np.mean([t["pnl"] for t in losses]) if losses else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else float("inf")

    # Max drawdown
    values = [e["value"] for e in equity_curve]
    peak = capital
    max_dd = 0.0
    for v in values:
        peak = max(peak, v)
        dd = (peak - v) / peak
        max_dd = max(max_dd, dd)

    return {
        "symbol": symbol,
        "strategy": strategy_name,
        "start": start,
        "end": end,
        "starting_capital": capital,
        "final_value": round(final_value, 2),
        "total_return_pct": round(total_return, 2),
        "num_trades": num_trades,
        "win_rate_pct": round(win_rate, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 3),
        "max_drawdown_pct": round(max_dd * 100, 2),
        "trades": trades[-50:],        # last 50 trades
        "equity_curve": equity_curve,  # full curve for chart
    }
