"""Authentication routes: login, registration, and profile lookup."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..database import get_db, utc_now_iso
from ..models import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login")
def login(payload: LoginRequest) -> dict:
    with get_db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE lower(email) = lower(?)", (payload.email.strip(),)
        ).fetchone()
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    user_dict = {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "supplier_id": user["supplier_id"],
    }
    return {"access_token": create_access_token(user_dict), "token_type": "bearer", "user": user_dict}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> dict:
    email = payload.email.strip().lower()
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE lower(email) = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )
        supplier_id = payload.supplier_id
        if payload.role == "Supplier" and supplier_id is None:
            first_sup = conn.execute("SELECT id FROM suppliers ORDER BY id LIMIT 1").fetchone()
            supplier_id = int(first_sup["id"]) if first_sup else None

        cursor = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, role, supplier_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payload.name.strip(), email, hash_password(payload.password), payload.role, supplier_id, utc_now_iso()),
        )
        user_dict = {
            "id": cursor.lastrowid,
            "name": payload.name.strip(),
            "email": email,
            "role": payload.role,
            "supplier_id": supplier_id,
        }
    return {"access_token": create_access_token(user_dict), "token_type": "bearer", "user": user_dict}


@router.get("/me")
def me(user: dict = Depends(get_current_user)) -> dict:
    return {"user": user}
