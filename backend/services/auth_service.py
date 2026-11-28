import uuid
from datetime import datetime, timezone
from fastapi import HTTPException, status

from backend.core.database import db_session
from backend.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    write_audit_log,
)
from backend.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


def register_user(data: RegisterRequest) -> TokenResponse:
    email_normalized = data.email.strip().lower()
    now = datetime.now(timezone.utc).isoformat()
    user_id = f"USR-{uuid.uuid4().hex[:10].upper()}"
    password_hash = hash_password(data.password)

    with db_session() as conn:
        existing = conn.execute(
            "SELECT user_id FROM users WHERE email = ?",
            (email_normalized,),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        conn.execute(
            """
            INSERT INTO users (user_id, full_name, email, phone, password_hash, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (user_id, data.full_name.strip(), email_normalized, data.phone, password_hash, now, now),
        )
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="USER_REGISTERED",
            entity_type="user",
            entity_id=user_id,
            details={"email": email_normalized},
        )

    token = create_access_token(user_id=user_id, email=email_normalized)
    return TokenResponse(
        access_token=token,
        user_id=user_id,
        full_name=data.full_name.strip(),
        email=email_normalized,
    )


def authenticate_user(data: LoginRequest) -> TokenResponse:
    email_normalized = data.email.strip().lower()

    with db_session() as conn:
        user = conn.execute(
            """
            SELECT user_id, full_name, email, password_hash, is_active
            FROM users
            WHERE email = ?
            """,
            (email_normalized,),
        ).fetchone()

        if not user or not verify_password(data.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )

        write_audit_log(
            conn,
            actor_user_id=user["user_id"],
            action="USER_LOGIN",
            entity_type="user",
            entity_id=user["user_id"],
        )

    token = create_access_token(user_id=user["user_id"], email=user["email"])
    return TokenResponse(
        access_token=token,
        user_id=user["user_id"],
        full_name=user["full_name"],
        email=user["email"],
    )