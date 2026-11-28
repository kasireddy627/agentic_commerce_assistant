from fastapi import APIRouter, status
from backend.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from backend.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    return register_user(payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    return authenticate_user(payload)