"""
Historical data loader for backtesting.
"""
import yfinance as yf
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def get_historical(symbol: str, start: str, end: str, interval: str = "1d") -> pd.DataFrame:
    """
    Fetch historical OHLCV data for a symbol between start and end dates.
    Dates should be in 'YYYY-MM-DD' format.
    """
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start, end=end, interval=interval)
        if df.empty:
            return pd.DataFrame()
        df.index = pd.to_datetime(df.index)
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.dropna(inplace=True)
        return df
    except Exception as e:
        logger.error(f"Historical fetch failed for {symbol}: {e}")
        return pd.DataFrame()
