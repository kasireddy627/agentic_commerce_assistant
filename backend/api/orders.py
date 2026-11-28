from fastapi import APIRouter, Depends, status

from backend.core.security import get_current_user
from backend.schemas.order import (
    OrderCreateRequest,
    OrderDetailResponse,
    OrderPreviewRequest,
    OrderPreviewResponse,
    OrderResponse,
)
from backend.services import order_service

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(payload: OrderPreviewRequest, current_user=Depends(get_current_user)):
    return order_service.preview_order(current_user["user_id"], payload)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreateRequest, current_user=Depends(get_current_user)):
    return order_service.create_order(current_user["user_id"], payload)


@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order(order_id: str, current_user=Depends(get_current_user)):
    return order_service.get_order_detail(current_user["user_id"], order_id)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(order_id: str, current_user=Depends(get_current_user)):
    return order_service.cancel_order(current_user["user_id"], order_id)