"""
Market data fetcher using yfinance.
Fetches real-time and historical OHLCV data.
No API key required.
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def get_latest_price(symbol: str) -> Optional[float]:
    """Get the most recent trade price for a symbol."""
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period="1d", interval="1m")
        if data.empty:
            return None
        return float(data["Close"].iloc[-1])
    except Exception as e:
        logger.error(f"Failed to fetch price for {symbol}: {e}")
        return None


def get_ohlcv(symbol: str, period: str = "1d", interval: str = "1m") -> pd.DataFrame:
    """
    Fetch OHLCV data for a symbol.
    Returns a DataFrame with columns: Open, High, Low, Close, Volume
    """
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        if df.empty:
            return pd.DataFrame()
        df.index = pd.to_datetime(df.index)
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.dropna(inplace=True)
        return df
    except Exception as e:
        logger.error(f"Failed to fetch OHLCV for {symbol}: {e}")
        return pd.DataFrame()


def get_bulk_prices(symbols: list[str]) -> dict[str, float]:
    """Fetch the latest price for multiple symbols at once."""
    prices = {}
    try:
        data = yf.download(symbols, period="1d", interval="1m",
                           group_by="ticker", progress=False, auto_adjust=True)
        for symbol in symbols:
            try:
                if len(symbols) == 1:
                    price = float(data["Close"].iloc[-1])
                else:
                    price = float(data[symbol]["Close"].iloc[-1])
                prices[symbol] = price
            except Exception:
                prices[symbol] = None
    except Exception as e:
        logger.error(f"Bulk price fetch failed: {e}")
    return prices


def get_intraday_bars(symbol: str, lookback_days: int = 5) -> pd.DataFrame:
    """Get intraday bars for chart rendering (past N trading days)."""
    try:
        period = f"{lookback_days}d"
        return get_ohlcv(symbol, period=period, interval="1m")
    except Exception as e:
        logger.error(f"Intraday bar fetch failed for {symbol}: {e}")
        return pd.DataFrame()
