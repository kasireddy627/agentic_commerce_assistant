from typing import List

from fastapi import APIRouter, Depends, Query, status

from backend.core.security import get_current_user
from backend.schemas.user import (
    AddressCreateRequest,
    AddressResponse,
    AddressUpdateRequest,
    PasswordChangeRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from backend.schemas.order import OrderResponse
from backend.services import user_service, order_service


router = APIRouter(prefix="/users", tags=["Users"])


# =========================================================
# USER PROFILE
# =========================================================

@router.get("/me", response_model=UserProfileResponse)
def read_me(current_user=Depends(get_current_user)):
    return user_service.get_profile(current_user["user_id"])


@router.patch("/me", response_model=UserProfileResponse)
def patch_me(
    payload: UserProfileUpdateRequest,
    current_user=Depends(get_current_user),
):
    return user_service.update_profile(current_user["user_id"], payload)


@router.post("/me/password")
def update_password(
    payload: PasswordChangeRequest,
    current_user=Depends(get_current_user),
):
    return user_service.change_password(current_user["user_id"], payload)


# =========================================================
# USER ADDRESSES
# =========================================================

@router.get("/me/addresses", response_model=List[AddressResponse])
def get_addresses(current_user=Depends(get_current_user)):
    return user_service.list_addresses(current_user["user_id"])


@router.post(
    "/me/addresses",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_address(
    payload: AddressCreateRequest,
    current_user=Depends(get_current_user),
):
    return user_service.create_address(current_user["user_id"], payload)


@router.patch("/me/addresses/{address_id}", response_model=AddressResponse)
def edit_address(
    address_id: str,
    payload: AddressUpdateRequest,
    current_user=Depends(get_current_user),
):
    return user_service.update_address(
        current_user["user_id"],
        address_id,
        payload,
    )


@router.delete("/me/addresses/{address_id}")
def remove_address(
    address_id: str,
    current_user=Depends(get_current_user),
):
    return user_service.delete_address(current_user["user_id"], address_id)


# =========================================================
# USER ORDER HISTORY
# =========================================================

@router.get("/me/orders", response_model=List[OrderResponse])
def get_my_orders(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
):
    return order_service.list_user_orders(
        current_user["user_id"],
        limit=limit,
        offset=offset,
    )