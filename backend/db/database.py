"""
SQLite database layer — stores trades, snapshots, and bot events.
Uses aiosqlite for async access.
"""
import aiosqlite
import asyncio
from datetime import datetime
from config import settings

DB_PATH = settings.db_path


async def init_db():
    """Create tables if they don't exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT NOT NULL,
                symbol      TEXT NOT NULL,
                side        TEXT NOT NULL,   -- BUY / SELL
                qty         REAL NOT NULL,
                price       REAL NOT NULL,
                strategy    TEXT,
                pnl         REAL DEFAULT 0,
                status      TEXT DEFAULT 'FILLED'  -- FILLED / CANCELLED
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS portfolio_snapshots (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT NOT NULL,
                cash        REAL NOT NULL,
                equity      REAL NOT NULL,
                total_value REAL NOT NULL,
                daily_pnl   REAL NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_events (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT NOT NULL,
                event_type  TEXT NOT NULL,  -- START / STOP / SIGNAL / ERROR
                message     TEXT
            )
        """)
        await db.commit()


async def insert_trade(symbol: str, side: str, qty: float, price: float,
                       strategy: str, pnl: float = 0.0) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO trades (timestamp, symbol, side, qty, price, strategy, pnl)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (datetime.utcnow().isoformat(), symbol, side, qty, price, strategy, pnl)
        )
        await db.commit()
        return cursor.lastrowid


async def get_trades(limit: int = 100, symbol: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if symbol:
            cursor = await db.execute(
                "SELECT * FROM trades WHERE symbol=? ORDER BY id DESC LIMIT ?",
                (symbol, limit)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM trades ORDER BY id DESC LIMIT ?", (limit,)
            )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def insert_snapshot(cash: float, equity: float, total_value: float, daily_pnl: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO portfolio_snapshots (timestamp, cash, equity, total_value, daily_pnl)
               VALUES (?, ?, ?, ?, ?)""",
            (datetime.utcnow().isoformat(), cash, equity, total_value, daily_pnl)
        )
        await db.commit()


async def get_snapshots(limit: int = 200):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM portfolio_snapshots ORDER BY id DESC LIMIT ?", (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in reversed(rows)]


async def log_event(event_type: str, message: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO bot_events (timestamp, event_type, message) VALUES (?, ?, ?)",
            (datetime.utcnow().isoformat(), event_type, message)
        )
        await db.commit()
