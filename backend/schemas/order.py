from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class OrderPreviewRequest(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=10)
    address_id: str


class OrderPreviewResponse(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_amount: float
    currency: str
    available_quantity: int
    address_id: str
    shipping_address: Dict[str, Any]


class OrderCreateRequest(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=10)
    address_id: str


class OrderResponse(BaseModel):
    order_id: str
    user_id: str
    product_id: str
    product_name_snapshot: str
    quantity: int
    unit_price: float
    total_amount: float
    currency: str
    status: str
    address_id: str
    summary_version: int
    created_at: str


class OrderDetailResponse(OrderResponse):
    shipping_snapshot: Dict[str, Any]
    approval_events: List[Dict[str, Any]] = Field(default_factory=list)
    payment: Optional[Dict[str, Any]] = None