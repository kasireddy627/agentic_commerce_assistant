from typing import Optional
from pydantic import BaseModel, Field


class PaymentApprovalRequest(BaseModel):
    total_amount: float = Field(..., gt=0)
    summary_version: int = Field(..., ge=1)
    confirmation_text: str = Field(default="Proceed")


class PaymentApprovalResponse(BaseModel):
    event_id: str
    order_id: str
    summary_version: int
    approved_amount: float
    timestamp: str


class PaymentProcessRequest(BaseModel):
    idempotency_key: str = Field(..., min_length=8, max_length=100)


class PaymentProcessResponse(BaseModel):
    payment_id: str
    order_id: str
    amount: float
    status: str
    provider_reference: str
    created_at: str


class PaymentWebhookRequest(BaseModel):
    order_id: str
    provider_reference: str
    status: str = Field(..., pattern="^(SUCCEEDED|FAILED)$")
    signature: str