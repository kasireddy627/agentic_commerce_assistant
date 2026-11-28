from fastapi import APIRouter, Depends

from backend.core.security import get_current_user
from backend.schemas.payment import (
    PaymentApprovalRequest,
    PaymentApprovalResponse,
    PaymentProcessRequest,
    PaymentProcessResponse,
    PaymentWebhookRequest,
)
from backend.services import payment_service

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/{order_id}/approval", response_model=PaymentApprovalResponse)
def approve_payment(
    order_id: str,
    payload: PaymentApprovalRequest,
    current_user=Depends(get_current_user),
):
    return payment_service.record_payment_approval(current_user["user_id"], order_id, payload)


@router.post("/{order_id}/process", response_model=PaymentProcessResponse)
def process_payment(
    order_id: str,
    payload: PaymentProcessRequest,
    current_user=Depends(get_current_user),
):
    return payment_service.process_payment(current_user["user_id"], order_id, payload)


@router.post("/webhook")
def payment_webhook(payload: PaymentWebhookRequest):
    return payment_service.handle_webhook(payload)