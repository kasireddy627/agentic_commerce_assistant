import json
import uuid
from datetime import datetime, timezone
from typing import List
from fastapi import HTTPException, status

from backend.core.database import db_session
from backend.core.security import write_audit_log
from backend.schemas.order import (
    OrderCreateRequest,
    OrderDetailResponse,
    OrderPreviewRequest,
    OrderPreviewResponse,
    OrderResponse,
)
from backend.services.inventory import check_bulk_stock, release_reservation, reserve_stock
from backend.services.product_catalog import get_product_by_id


def _get_user_address(conn, user_id: str, address_id: str) -> dict:
    row = conn.execute(
        "SELECT * FROM addresses WHERE address_id = ? AND user_id = ?",
        (address_id, user_id),
    ).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Delivery address not found for your account.",
        )
    return dict(row)


def preview_order(user_id: str, payload: OrderPreviewRequest) -> OrderPreviewResponse:
    product = get_product_by_id(payload.product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    stock_map = check_bulk_stock([payload.product_id])
    stock = stock_map.get(payload.product_id)
    available = stock.available_quantity if stock else 0

    if available < payload.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {available} unit(s) available for {product['name']}.",
        )

    with db_session() as conn:
        address = _get_user_address(conn, user_id, payload.address_id)

    unit_price = float(product["price"])
    total_amount = round(unit_price * payload.quantity, 2)

    return OrderPreviewResponse(
        product_id=product["product_id"],
        product_name=product["name"],
        quantity=payload.quantity,
        unit_price=unit_price,
        total_amount=total_amount,
        currency=product["currency"],
        available_quantity=available,
        address_id=address["address_id"],
        shipping_address=address,
    )


def create_order(user_id: str, payload: OrderCreateRequest) -> OrderResponse:
    product = get_product_by_id(payload.product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    unit_price = float(product["price"])
    total_amount = round(unit_price * payload.quantity, 2)
    order_id = f"ORD-{uuid.uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc).isoformat()

    with db_session() as conn:
        address = _get_user_address(conn, user_id, payload.address_id)
        shipping_snapshot = {
            "label": address["label"],
            "recipient_name": address["recipient_name"],
            "phone": address["phone"],
            "line1": address["line1"],
            "line2": address["line2"],
            "city": address["city"],
            "state": address["state"],
            "postal_code": address["postal_code"],
            "country": address["country"],
        }

        conn.execute(
            """
            INSERT INTO orders (
                order_id, user_id, product_id, product_name_snapshot,
                quantity, unit_price, total_amount, currency, status,
                address_id, shipping_snapshot_json, summary_version, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'RESERVED', ?, ?, 1, ?)
            """,
            (
                order_id,
                user_id,
                product["product_id"],
                product["name"],
                payload.quantity,
                unit_price,
                total_amount,
                product["currency"],
                address["address_id"],
                json.dumps(shipping_snapshot),
                now,
            ),
        )

        # Atomically reserve stock inside the same transaction
        reserve_stock(conn, order_id, product["product_id"], payload.quantity)

        # Record HITL Checkpoint 1 (Product Selection)
        conn.execute(
            """
            INSERT INTO approval_events (event_id, order_id, user_id, approval_type, summary_version, timestamp)
            VALUES (?, ?, ?, 'PRODUCT_SELECTION', 1, ?)
            """,
            (f"APR-{uuid.uuid4().hex[:10].upper()}", order_id, user_id, now),
        )

        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="ORDER_CREATED",
            entity_type="order",
            entity_id=order_id,
            details={"product_id": product["product_id"], "quantity": payload.quantity, "total_amount": total_amount},
        )

        row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()

    return OrderResponse(**{k: row[k] for k in OrderResponse.model_fields.keys()})


def list_user_orders(user_id: str, limit: int = 20, offset: int = 0) -> List[OrderResponse]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT * FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset),
        ).fetchall()
    return [OrderResponse(**{k: r[k] for k in OrderResponse.model_fields.keys()}) for r in rows]


def get_order_detail(user_id: str, order_id: str) -> OrderDetailResponse:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM orders WHERE order_id = ? AND user_id = ?",
            (order_id, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        approvals = conn.execute(
            "SELECT * FROM approval_events WHERE order_id = ? ORDER BY timestamp ASC",
            (order_id,),
        ).fetchall()
        payment = conn.execute(
            "SELECT * FROM payments WHERE order_id = ? ORDER BY created_at DESC LIMIT 1",
            (order_id,),
        ).fetchone()

    base = {k: row[k] for k in OrderResponse.model_fields.keys()}
    return OrderDetailResponse(
        **base,
        shipping_snapshot=json.loads(row["shipping_snapshot_json"]),
        approval_events=[dict(a) for a in approvals],
        payment=dict(payment) if payment else None,
    )


def cancel_order(user_id: str, order_id: str) -> OrderResponse:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM orders WHERE order_id = ? AND user_id = ?",
            (order_id, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if row["status"] not in ("PENDING_APPROVAL", "RESERVED"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel an order in '{row['status']}' status.",
            )

        release_reservation(conn, order_id)
        conn.execute("UPDATE orders SET status = 'CANCELLED' WHERE order_id = ?", (order_id,))
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="ORDER_CANCELLED",
            entity_type="order",
            entity_id=order_id,
        )
        updated = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()

    return OrderResponse(**{k: updated[k] for k in OrderResponse.model_fields.keys()})