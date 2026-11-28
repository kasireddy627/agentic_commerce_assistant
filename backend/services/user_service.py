import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List
from fastapi import HTTPException, status

from backend.core.database import db_session
from backend.core.security import hash_password, verify_password, write_audit_log
from backend.schemas.user import (
    AddressCreateRequest,
    AddressResponse,
    AddressUpdateRequest,
    PasswordChangeRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
)


def _row_to_address(row) -> AddressResponse:
    data = dict(row)
    data["is_default"] = bool(data["is_default"])
    return AddressResponse(**data)


def get_profile(user_id: str) -> UserProfileResponse:
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT user_id, full_name, email, phone, is_active, created_at, updated_at
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    data = dict(row)
    data["is_active"] = bool(data["is_active"])
    return UserProfileResponse(**data)


def update_profile(user_id: str, payload: UserProfileUpdateRequest) -> UserProfileResponse:
    updates: Dict[str, Any] = {}
    if payload.full_name is not None:
        updates["full_name"] = payload.full_name.strip()
    if payload.email is not None:
        updates["email"] = payload.email.strip().lower()
    if payload.phone is not None:
        updates["phone"] = payload.phone.strip()

    if not updates:
        return get_profile(user_id)

    now = datetime.now(timezone.utc).isoformat()
    updates["updated_at"] = now

    with db_session() as conn:
        if "email" in updates:
            conflict = conn.execute(
                "SELECT user_id FROM users WHERE email = ? AND user_id != ?",
                (updates["email"], user_id),
            ).fetchone()
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email is already in use by another account.",
                )

        set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
        values = list(updates.values()) + [user_id]
        conn.execute(f"UPDATE users SET {set_clause} WHERE user_id = ?", values)

        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="PROFILE_UPDATED",
            entity_type="user",
            entity_id=user_id,
            details={"updated_fields": [k for k in updates.keys() if k != "updated_at"]},
        )

    return get_profile(user_id)


def change_password(user_id: str, payload: PasswordChangeRequest) -> Dict[str, str]:
    now = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row or not verify_password(payload.current_password, row["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        new_hash = hash_password(payload.new_password)
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE user_id = ?",
            (new_hash, now, user_id),
        )
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="PASSWORD_CHANGED",
            entity_type="user",
            entity_id=user_id,
        )
    return {"message": "Password updated successfully."}


def list_addresses(user_id: str) -> List[AddressResponse]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT * FROM addresses
            WHERE user_id = ?
            ORDER BY is_default DESC, created_at DESC
            """,
            (user_id,),
        ).fetchall()
    return [_row_to_address(r) for r in rows]


def create_address(user_id: str, payload: AddressCreateRequest) -> AddressResponse:
    address_id = f"ADDR-{uuid.uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc).isoformat()

    with db_session() as conn:
        existing_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM addresses WHERE user_id = ?",
            (user_id,),
        ).fetchone()["cnt"]

        is_default = 1 if (payload.is_default or existing_count == 0) else 0
        if is_default:
            conn.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))

        conn.execute(
            """
            INSERT INTO addresses (
                address_id, user_id, label, recipient_name, phone,
                line1, line2, city, state, postal_code, country, is_default, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                address_id,
                user_id,
                payload.label.strip(),
                payload.recipient_name.strip(),
                payload.phone.strip(),
                payload.line1.strip(),
                payload.line2.strip() if payload.line2 else None,
                payload.city.strip(),
                payload.state.strip(),
                payload.postal_code.strip(),
                payload.country.strip(),
                is_default,
                now,
            ),
        )
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="ADDRESS_ADDED",
            entity_type="address",
            entity_id=address_id,
            details={"city": payload.city.strip(), "is_default": bool(is_default)},
        )
        row = conn.execute(
            "SELECT * FROM addresses WHERE address_id = ? AND user_id = ?",
            (address_id, user_id),
        ).fetchone()

    return _row_to_address(row)


def update_address(user_id: str, address_id: str, payload: AddressUpdateRequest) -> AddressResponse:
    raw = payload.model_dump(exclude_unset=True)
    if not raw:
        with db_session() as conn:
            row = conn.execute(
                "SELECT * FROM addresses WHERE address_id = ? AND user_id = ?",
                (address_id, user_id),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")
            return _row_to_address(row)

    with db_session() as conn:
        existing = conn.execute(
            "SELECT * FROM addresses WHERE address_id = ? AND user_id = ?",
            (address_id, user_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")

        if raw.get("is_default") is True:
            conn.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        if "is_default" in raw:
            raw["is_default"] = 1 if raw["is_default"] else 0

        set_clause = ", ".join(f"{k} = ?" for k in raw.keys())
        values = list(raw.values()) + [address_id, user_id]
        conn.execute(
            f"UPDATE addresses SET {set_clause} WHERE address_id = ? AND user_id = ?",
            values,
        )
        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="ADDRESS_UPDATED",
            entity_type="address",
            entity_id=address_id,
            details={"updated_fields": list(raw.keys())},
        )
        row = conn.execute(
            "SELECT * FROM addresses WHERE address_id = ? AND user_id = ?",
            (address_id, user_id),
        ).fetchone()

    return _row_to_address(row)


def delete_address(user_id: str, address_id: str) -> Dict[str, str]:
    with db_session() as conn:
        existing = conn.execute(
            "SELECT is_default FROM addresses WHERE address_id = ? AND user_id = ?",
            (address_id, user_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")

        conn.execute(
            "DELETE FROM addresses WHERE address_id = ? AND user_id = ?",
            (address_id, user_id),
        )
        if existing["is_default"]:
            next_addr = conn.execute(
                "SELECT address_id FROM addresses WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            if next_addr:
                conn.execute(
                    "UPDATE addresses SET is_default = 1 WHERE address_id = ?",
                    (next_addr["address_id"],),
                )

        write_audit_log(
            conn,
            actor_user_id=user_id,
            action="ADDRESS_DELETED",
            entity_type="address",
            entity_id=address_id,
        )
    return {"message": "Address deleted."}