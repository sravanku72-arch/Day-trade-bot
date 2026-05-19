"""
Alpaca Markets broker integration.
Uses Alpaca's REST API for live / paper trading.
Set ALPACA_API_KEY and ALPACA_SECRET_KEY in your .env file.
Paper endpoint: https://paper-api.alpaca.markets
Live endpoint:  https://api.alpaca.markets
"""
import httpx
import logging
from typing import Optional
from broker.base import BaseBroker, Order, OrderSide
from config import settings

logger = logging.getLogger(__name__)

HEADERS = {
    "APCA-API-KEY-ID": settings.alpaca_api_key or "",
    "APCA-API-SECRET-KEY": settings.alpaca_secret_key or "",
    "Content-Type": "application/json",
}
BASE = settings.alpaca_base_url


class AlpacaBroker(BaseBroker):
    """Alpaca Markets broker (paper or live)."""

    def _get(self, path: str) -> dict:
        r = httpx.get(f"{BASE}{path}", headers=HEADERS, timeout=10)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, data: dict) -> dict:
        r = httpx.post(f"{BASE}{path}", headers=HEADERS, json=data, timeout=10)
        r.raise_for_status()
        return r.json()

    def _delete(self, path: str) -> dict:
        r = httpx.delete(f"{BASE}{path}", headers=HEADERS, timeout=10)
        r.raise_for_status()
        return r.json()

    # ──────────────────────────────────────────────────────────────────────

    def get_account(self) -> dict:
        acc = self._get("/v2/account")
        equity = float(acc.get("equity", 0))
        cash = float(acc.get("cash", 0))
        return {
            "cash": cash,
            "equity": equity - cash,
            "total_value": equity,
            "buying_power": float(acc.get("buying_power", 0)),
            "daily_pnl": float(acc.get("equity", 0)) - float(acc.get("last_equity", equity)),
        }

    def place_order(self, symbol: str, side: OrderSide, qty: float) -> Order:
        payload = {
            "symbol": symbol,
            "qty": str(round(qty, 0)),  # Alpaca requires integer qty for stocks
            "side": side.lower(),
            "type": "market",
            "time_in_force": "day",
        }
        resp = self._post("/v2/orders", payload)
        return Order(
            symbol=symbol,
            side=side,
            qty=qty,
            price=float(resp.get("filled_avg_price") or 0),
            order_id=resp.get("id", ""),
            status=resp.get("status", "pending"),
        )

    def get_positions(self) -> list[dict]:
        positions = self._get("/v2/positions")
        return [
            {
                "symbol": p["symbol"],
                "qty": float(p["qty"]),
                "avg_price": float(p["avg_entry_price"]),
                "current_price": float(p["current_price"]),
                "market_value": float(p["market_value"]),
                "unrealized_pnl": float(p["unrealized_pl"]),
                "unrealized_pnl_pct": float(p["unrealized_plpc"]) * 100,
            }
            for p in positions
        ]

    def get_position(self, symbol: str) -> Optional[dict]:
        try:
            p = self._get(f"/v2/positions/{symbol}")
            return {
                "symbol": p["symbol"],
                "qty": float(p["qty"]),
                "avg_price": float(p["avg_entry_price"]),
                "current_price": float(p["current_price"]),
            }
        except Exception:
            return None

    def close_position(self, symbol: str) -> Optional[Order]:
        try:
            resp = self._delete(f"/v2/positions/{symbol}")
            return Order(
                symbol=symbol,
                side="SELL",
                qty=float(resp.get("qty", 0)),
                price=float(resp.get("filled_avg_price") or 0),
                order_id=resp.get("id", ""),
                status="FILLED",
            )
        except Exception as e:
            logger.error(f"Failed to close position {symbol}: {e}")
            return None
