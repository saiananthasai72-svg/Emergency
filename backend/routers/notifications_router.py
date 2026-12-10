"""System notifications and alert management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import get_current_user
from ..database import get_db

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    category: str | None = Query(default=None),
    unread_only: bool = Query(default=False),
    _: dict = Depends(get_current_user),
) -> dict:
    query = "SELECT * FROM notifications WHERE 1 = 1"
    params: list = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if unread_only:
        query += " AND is_read = 0"
    query += " ORDER BY id DESC LIMIT 100"

    with get_db() as conn:
        items = [dict(r) for r in conn.execute(query, params).fetchall()]
        unread_count = conn.execute("SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()[0]
    return {"notifications": items, "unread_count": unread_count}


@router.patch("/{notification_id}/read")
def mark_read(notification_id: int, _: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,))
        unread_count = conn.execute("SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()[0]
    return {"marked": True, "unread_count": unread_count}


@router.post("/read-all")
def mark_all_read(_: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = 1")
    return {"marked_all": True, "unread_count": 0}
