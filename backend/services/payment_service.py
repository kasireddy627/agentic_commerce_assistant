import uuid
from datetime import datetime, timezone
from fastapi import HTTPException, status

from backend.core.database import db_session
from backend.core.security import write_audit_log
from backend.schemas.payment import (
    PaymentApprovalRequest,
    PaymentApprovalResponse,
    PaymentProcessRequest,
    PaymentProcessResponse,
    PaymentWebhookRequest,
)
from backend.services.inventory import finalize_reservation, release_reservation


def record_payment_approval(
    user_id: str, order_id: str, payload: PaymentApprovalRequest
) -> PaymentApprovalResponse:
    if payload.confirmation_text.strip().lower() not in ("proceed", "approve", "approve & pay"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation ('Proceed') is required to authorize payment.",
        )

    now = datetime.now(timezone.utc).isoformat()
    event_id = f"APR-{uuid.uuid4().hex[:10].upper()}"

    with db_session() as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE order_id = ? AND user_id = ?",
            (order_id, user_id),
        ).fetchone()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order["status"] not in ("PENDING_APPROVAL", "RESERVED"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Order cannot be approved in '{order['status']}' status.",
            )

        if payload.summary_version != order["summary_version"]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Order summary has changed. Please review the latest summary before approving.",
            )

        if round(payload.total_amount, 2) != round(float(order["total_amount"]), 2):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Approved amount does not match the current order total.",
            )

        conn.execute(
            """
            INSERT INTO approval_events (event_id, order_id, user_id, approval_type, summary_version, timestamp)
            VALUES (?, ?, ?, 'PAYMENT_APPROVAL', ?, ?)
            """,
            (event_id, order_id, user_id, order["summary_version"], now),
        )
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="PAYMENT_APPROVED",
            entity_type="order",
            entity_id=order_id,
            details={"summary_version": order["summary_version"], "amount": order["total_amount"]},
        )

    return PaymentApprovalResponse(
        event_id=event_id,
        order_id=order_id,
        summary_version=order["summary_version"],
        approved_amount=float(order["total_amount"]),
        timestamp=now,
    )


def process_payment(
    user_id: str, order_id: str, payload: PaymentProcessRequest
) -> PaymentProcessResponse:
    now = datetime.now(timezone.utc).isoformat()

    with db_session() as conn:
        # Idempotency check
        existing_payment = conn.execute(
            "SELECT * FROM payments WHERE idempotency_key = ? AND user_id = ?",
            (payload.idempotency_key, user_id),
        ).fetchone()
        if existing_payment:
            return PaymentProcessResponse(
                payment_id=existing_payment["payment_id"],
                order_id=existing_payment["order_id"],
                amount=existing_payment["amount"],
                status=existing_payment["status"],
                provider_reference=existing_payment["provider_reference"],
                created_at=existing_payment["created_at"],
            )

        order = conn.execute(
            "SELECT * FROM orders WHERE order_id = ? AND user_id = ?",
            (order_id, user_id),
        ).fetchone()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if order["status"] == "PAID":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is already paid.")

        if order["status"] != "RESERVED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Order in '{order['status']}' status cannot be paid.",
            )

        # Verify HITL Checkpoint 2 approval for the current summary_version
        approval = conn.execute(
            """
            SELECT event_id FROM approval_events
            WHERE order_id = ? AND user_id = ? AND approval_type = 'PAYMENT_APPROVAL' AND summary_version = ?
            """,
            (order_id, user_id, order["summary_version"]),
        ).fetchone()
        if not approval:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Explicit payment approval is required before processing payment.",
            )

        payment_id = f"PAY-{uuid.uuid4().hex[:10].upper()}"
        provider_ref = f"rzp_test_{uuid.uuid4().hex[:12]}"

        conn.execute(
            """
            INSERT INTO payments (payment_id, order_id, user_id, provider_reference, idempotency_key, amount, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'SUCCEEDED', ?)
            """,
            (payment_id, order_id, user_id, provider_ref, payload.idempotency_key, order["total_amount"], now),
        )

        finalize_reservation(conn, order_id)
        conn.execute("UPDATE orders SET status = 'PAID' WHERE order_id = ?", (order_id,))

        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="PAYMENT_PROCESSED",
            entity_type="payment",
            entity_id=payment_id,
            details={"order_id": order_id, "provider_reference": provider_ref, "amount": order["total_amount"]},
        )

    return PaymentProcessResponse(
        payment_id=payment_id,
        order_id=order_id,
        amount=float(order["total_amount"]),
        status="SUCCEEDED",
        provider_reference=provider_ref,
        created_at=now,
    )


def handle_webhook(payload: PaymentWebhookRequest) -> dict:
    # MVP test signature check
    if not payload.signature or len(payload.signature) < 8:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    with db_session() as conn:
        order = conn.execute("SELECT * FROM orders WHERE order_id = ?", (payload.order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        if payload.status == "SUCCEEDED" and order["status"] != "PAID":
            finalize_reservation(conn, payload.order_id)
            conn.execute("UPDATE orders SET status = 'PAID' WHERE order_id = ?", (payload.order_id,))
        elif payload.status == "FAILED" and order["status"] == "RESERVED":
            release_reservation(conn, payload.order_id)
            conn.execute("UPDATE orders SET status = 'FAILED' WHERE order_id = ?", (payload.order_id,))

        write_audit_log(
            conn,
            actor_user_id=order["user_id"],
            action="PAYMENT_WEBHOOK_PROCESSED",
            entity_type="order",
            entity_id=payload.order_id,
            details={"status": payload.status, "provider_reference": payload.provider_reference},
        )

    return {"received": True, "order_id": payload.order_id, "status": payload.status}