"""
WebSocket Routes — Phase 11 Real-time Updates

Provides live dashboard metrics, inventory alerts, and PO status updates
to connected frontend clients.
"""

import asyncio
import json
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, Set

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.database.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])

# ---------------------------------------------------------------------------
# Connection Manager
# ---------------------------------------------------------------------------

class ConnectionManager:
    """Tracks all active WebSocket connections."""

    def __init__(self) -> None:
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)
        logger.info(f"WS connected. Active: {len(self.active)}")

    def disconnect(self, ws: WebSocket) -> None:
        self.active.discard(ws)
        logger.info(f"WS disconnected. Active: {len(self.active)}")

    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcast a JSON message to every connected client."""
        payload = json.dumps(message)
        dead = set()
        for ws in list(self.active):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_to(self, ws: WebSocket, message: Dict[str, Any]) -> None:
        try:
            await ws.send_text(json.dumps(message))
        except Exception:
            self.disconnect(ws)


manager = ConnectionManager()


# ---------------------------------------------------------------------------
# Data helpers (pull live metrics from DB)
# ---------------------------------------------------------------------------

def _get_executive_metrics(db: Session) -> Dict[str, Any]:
    from app.models.purchasing import PurchaseOrder
    today = date.today()
    orders = db.query(PurchaseOrder).filter(
        PurchaseOrder.created_at >= today,
        PurchaseOrder.status == "COMPLETED",
    ).all()
    revenue = sum((o.total_amount or 0) for o in orders)
    return {
        "type":           "executive_metrics_update",
        "revenue_today":  revenue,
        "orders_today":   len(orders),
        "timestamp":      datetime.utcnow().isoformat(),
    }


def _get_inventory_alert(db: Session) -> Dict[str, Any]:
    from app.models.inventory import InventoryStock
    low = db.query(InventoryStock).filter(
        InventoryStock.quantity_in_stock <= InventoryStock.reorder_point,
        InventoryStock.is_active == True,
    ).count()
    return {
        "type":               "inventory_update",
        "low_stock_count":    low,
        "timestamp":          datetime.utcnow().isoformat(),
    }


def _get_po_status(db: Session) -> Dict[str, Any]:
    from app.models.purchasing import PurchaseOrder
    open_pos = db.query(PurchaseOrder).filter(
        PurchaseOrder.status.in_(["PENDING", "CONFIRMED"])
    ).count()
    return {
        "type":       "po_status_update",
        "open_pos":   open_pos,
        "timestamp":  datetime.utcnow().isoformat(),
    }


# ---------------------------------------------------------------------------
# WebSocket Endpoint
# ---------------------------------------------------------------------------

@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, db: Session = Depends(get_db)):
    """
    Main WebSocket endpoint.

    Clients connect here and receive periodic real-time metric pushes:
    - executive_metrics_update  every 10 s
    - inventory_update          every 15 s
    - po_status_update          every 20 s
    - ping                      every 25 s (keep-alive)
    """
    await manager.connect(ws)

    # Send initial full snapshot
    try:
        await manager.send_to(ws, _get_executive_metrics(db))
        await manager.send_to(ws, _get_inventory_alert(db))
        await manager.send_to(ws, _get_po_status(db))
    except Exception as exc:
        logger.error(f"WS initial snapshot error: {exc}")

    tick = 0
    try:
        while True:
            # Non-blocking wait; listen for client messages (or disconnect)
            try:
                raw = await asyncio.wait_for(ws.receive_text(), timeout=5.0)
                msg = json.loads(raw)
                # Handle client-initiated requests
                if msg.get("action") == "get_snapshot":
                    await manager.send_to(ws, _get_executive_metrics(db))
                    await manager.send_to(ws, _get_inventory_alert(db))
                    await manager.send_to(ws, _get_po_status(db))
            except asyncio.TimeoutError:
                pass   # no message received, proceed to timed pushes

            tick += 1

            if tick % 2 == 0:   # every 10 s
                await manager.send_to(ws, _get_executive_metrics(db))

            if tick % 3 == 0:   # every 15 s
                await manager.send_to(ws, _get_inventory_alert(db))

            if tick % 4 == 0:   # every 20 s
                await manager.send_to(ws, _get_po_status(db))

            if tick % 5 == 0:   # every 25 s — keep-alive
                await manager.send_to(ws, {"type": "ping", "ts": datetime.utcnow().isoformat()})

    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as exc:
        logger.error(f"WS error: {exc}")
        manager.disconnect(ws)
