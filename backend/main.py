"""
FastAPI main application.
REST + WebSocket API for the trading bot dashboard.
"""
import asyncio
import logging
import ssl
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import settings
from db import database as db
from engine.bot import TradingBot
from engine.backtester import run_backtest
from data.market_data import get_intraday_bars

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# ─── WebSocket Connection Manager ────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()
bot: Optional[TradingBot] = None


# ─── Lifespan ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot
    await db.init_db()
    bot = TradingBot(broadcast_fn=manager.broadcast)
    logger.info("Database initialized. Bot ready.")
    yield
    if bot and bot.running:
        bot.stop()


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(title="Day Trading Bot API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── WebSocket ───────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    # Send current state immediately on connect
    if bot:
        await websocket.send_json(bot.get_state())
    try:
        while True:
            await websocket.receive_text()  # keep-alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ─── Bot Control ─────────────────────────────────────────────────────────────

@app.post("/api/bot/start")
async def start_bot():
    bot.start()
    return {"status": "started"}


@app.post("/api/bot/stop")
async def stop_bot():
    bot.stop()
    return {"status": "stopped"}


@app.get("/api/bot/status")
async def bot_status():
    return {"running": bot.running, "symbols": bot.get_symbols()}


# ─── Portfolio & Trades ──────────────────────────────────────────────────────

@app.get("/api/portfolio")
async def get_portfolio():
    account = bot.broker.get_account()
    positions = bot.broker.get_positions()
    snapshots = await db.get_snapshots(limit=200)
    return {"account": account, "positions": positions, "history": snapshots}


@app.get("/api/trades")
async def get_trades(limit: int = 100, symbol: str = None):
    trades = await db.get_trades(limit=limit, symbol=symbol)
    return {"trades": trades}


# ─── Strategies ──────────────────────────────────────────────────────────────

class StrategyUpdate(BaseModel):
    name: str
    enabled: bool
    params: dict = {}


@app.get("/api/strategies")
async def get_strategies():
    return {"strategies": bot.get_strategies()}


@app.put("/api/strategies")
async def update_strategy(update: StrategyUpdate):
    bot.update_strategy(update.name, update.enabled, update.params)
    return {"strategies": bot.get_strategies()}


# ─── Risk ────────────────────────────────────────────────────────────────────

@app.get("/api/risk")
async def get_risk():
    return bot.risk.to_dict()


@app.put("/api/risk")
async def update_risk(params: dict):
    bot.risk.update_params(params)
    return bot.risk.to_dict()


# ─── Symbols ─────────────────────────────────────────────────────────────────

class SymbolsUpdate(BaseModel):
    symbols: List[str]


@app.get("/api/symbols")
async def get_symbols():
    return {"symbols": bot.get_symbols()}


@app.put("/api/symbols")
async def update_symbols(body: SymbolsUpdate):
    bot.set_symbols(body.symbols)
    return {"symbols": bot.get_symbols()}


# ─── Chart Data ──────────────────────────────────────────────────────────────

@app.get("/api/chart/{symbol}")
async def get_chart_data(symbol: str, days: int = 3):
    loop = asyncio.get_event_loop()
    df = await loop.run_in_executor(None, get_intraday_bars, symbol.upper(), days)
    if df.empty:
        return {"bars": []}
    bars = [
        {
            "time": int(idx.timestamp()),
            "open": round(row["Open"], 4),
            "high": round(row["High"], 4),
            "low": round(row["Low"], 4),
            "close": round(row["Close"], 4),
            "volume": int(row["Volume"]),
        }
        for idx, row in df.iterrows()
    ]
    return {"symbol": symbol.upper(), "bars": bars}


# ─── Backtest ────────────────────────────────────────────────────────────────

class BacktestRequest(BaseModel):
    symbol: str
    strategy: str
    start: str
    end: str
    starting_capital: float = 100_000.0
    params: dict = {}


@app.post("/api/backtest")
async def run_backtest_endpoint(req: BacktestRequest):
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None, run_backtest,
        req.symbol, req.strategy, req.start, req.end,
        req.starting_capital, req.params or None
    )
    return result


# ─── Signals ─────────────────────────────────────────────────────────────────

@app.get("/api/signals")
async def get_signals():
    return {"signals": bot.signal_log}
