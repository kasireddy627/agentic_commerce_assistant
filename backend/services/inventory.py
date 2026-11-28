import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List
from fastapi import HTTPException, status

from backend.core.config import settings
from backend.core.database import db_session
from backend.schemas.product import InventoryStatus


def check_bulk_stock(product_ids: List[str]) -> Dict[str, InventoryStatus]:
    if not product_ids:
        return {}

    placeholders = ",".join("?" for _ in product_ids)
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT product_id, available_quantity, reserved_quantity
            FROM inventory
            WHERE product_id IN ({placeholders})
            """,
            product_ids,
        ).fetchall()

    result: Dict[str, InventoryStatus] = {}
    for r in rows:
        result[r["product_id"]] = InventoryStatus(
            product_id=r["product_id"],
            available_quantity=r["available_quantity"],
            reserved_quantity=r["reserved_quantity"],
            in_stock=r["available_quantity"] > 0,
        )
    return result


def reserve_stock(conn, order_id: str, product_id: str, quantity: int) -> str:
    """Atomically reserve stock inside an active SQLite3 transaction."""
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(minutes=settings.RESERVATION_TTL_MINUTES)).isoformat()

    cursor = conn.execute(
        """
        UPDATE inventory
        SET available_quantity = available_quantity - ?,
            reserved_quantity = reserved_quantity + ?,
            updated_at = ?
        WHERE product_id = ? AND available_quantity >= ?
        """,
        (quantity, quantity, now.isoformat(), product_id, quantity),
    )
    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Insufficient stock for product {product_id}.",
        )

    reservation_id = f"RES-{uuid.uuid4().hex[:10].upper()}"
    conn.execute(
        """
        INSERT INTO inventory_reservations (reservation_id, order_id, product_id, quantity, expires_at, status)
        VALUES (?, ?, ?, ?, ?, 'ACTIVE')
        """,
        (reservation_id, order_id, product_id, quantity, expires_at),
    )
    return reservation_id


def release_reservation(conn, order_id: str) -> None:
    """Restore reserved stock back to available_quantity when an order is cancelled."""
    now = datetime.now(timezone.utc).isoformat()
    res = conn.execute(
        """
        SELECT reservation_id, product_id, quantity
        FROM inventory_reservations
        WHERE order_id = ? AND status = 'ACTIVE'
        """,
        (order_id,),
    ).fetchone()

    if not res:
        return

    conn.execute(
        """
        UPDATE inventory
        SET available_quantity = available_quantity + ?,
            reserved_quantity = MAX(0, reserved_quantity - ?),
            updated_at = ?
        WHERE product_id = ?
        """,
        (res["quantity"], res["quantity"], now, res["product_id"]),
    )
    conn.execute(
        "UPDATE inventory_reservations SET status = 'RELEASED' WHERE reservation_id = ?",
        (res["reservation_id"],),
    )


def finalize_reservation(conn, order_id: str) -> None:
    """Commit reserved stock upon successful payment."""
    now = datetime.now(timezone.utc).isoformat()
    res = conn.execute(
        """
        SELECT reservation_id, product_id, quantity
        FROM inventory_reservations
        WHERE order_id = ? AND status = 'ACTIVE'
        """,
        (order_id,),
    ).fetchone()

    if not res:
        return

    conn.execute(
        """
        UPDATE inventory
        SET reserved_quantity = MAX(0, reserved_quantity - ?),
            updated_at = ?
        WHERE product_id = ?
        """,
        (res["quantity"], now, res["product_id"]),
    )
    conn.execute(
        "UPDATE inventory_reservations SET status = 'CONFIRMED' WHERE reservation_id = ?",
        (res["reservation_id"],),
    )