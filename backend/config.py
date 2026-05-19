"""
Configuration settings for the Day Trading Bot.
Reads from environment variables (.env file or system env).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    # ─── App ───────────────────────────────────────────────────────────────
    app_name: str = "DayTrader Bot"
    debug: bool = False

    # ─── Paper Trading ──────────────────────────────────────────────────────
    paper_trading: bool = True          # Use simulated orders (no real money)
    starting_capital: float = 100_000.0 # Starting virtual cash

    # ─── Alpaca (optional — only needed for live trading) ──────────────────
    alpaca_api_key: Optional[str] = Field(None, env="ALPACA_API_KEY")
    alpaca_secret_key: Optional[str] = Field(None, env="ALPACA_SECRET_KEY")
    alpaca_base_url: str = "https://paper-api.alpaca.markets"  # paper endpoint

    # ─── Market Data ───────────────────────────────────────────────────────
    default_symbols: list[str] = ["AAPL", "TSLA", "NVDA", "SPY", "QQQ"]
    data_interval: str = "1m"          # yfinance candle interval
    data_period: str = "1d"            # how much history to load per refresh
    poll_interval_seconds: int = 60    # how often the bot checks for signals

    # ─── Risk Management ───────────────────────────────────────────────────
    max_daily_loss_pct: float = 0.02   # Stop trading after 2% daily loss
    max_position_size_pct: float = 0.10  # Max 10% of portfolio per trade
    default_stop_loss_pct: float = 0.015 # 1.5% stop-loss per trade
    default_take_profit_pct: float = 0.03  # 3% take-profit per trade
    max_open_positions: int = 5

    # ─── Database ──────────────────────────────────────────────────────────
    db_path: str = "trading_bot.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
