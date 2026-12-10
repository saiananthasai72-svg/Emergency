"""Supply and regional supplier management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..auth import get_current_user, require_roles
from ..config import SUPPLY_CATEGORIES
from ..database import create_notification, get_db, utc_now_iso
from ..models import SupplyCreate, SupplyUpdate

router = APIRouter(prefix="/api", tags=["Supplies"])


@router.get("/suppliers")
def list_suppliers(_: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY id").fetchall()]
    return {"suppliers": rows}


@router.get("/supplies")
def list_supplies(
    category: str | None = Query(default=None),
    supplier_id: int | None = Query(default=None),
    low_stock_only: bool = Query(default=False),
    search: str | None = Query(default=None),
    _: dict = Depends(get_current_user),
) -> dict:
    query = """
        SELECT s.*, sup.name AS supplier_name, sup.region AS supplier_region
        FROM supplies s
        JOIN suppliers sup ON sup.id = s.supplier_id
        WHERE 1 = 1
    """
    params: list = []
    if category:
        query += " AND s.category = ?"
        params.append(category)
    if supplier_id:
        query += " AND s.supplier_id = ?"
        params.append(supplier_id)
    if low_stock_only:
        query += " AND s.quantity <= s.min_threshold"
    if search:
        query += " AND (lower(s.item_name) LIKE ? OR lower(s.category) LIKE ? OR lower(sup.name) LIKE ?)"
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat, pat])
    query += " ORDER BY s.category, sup.id, s.item_name"

    with get_db() as conn:
        items = [dict(r) for r in conn.execute(query, params).fetchall()]
        summary_rows = conn.execute(
            "SELECT category, SUM(quantity) AS total_qty FROM supplies GROUP BY category"
        ).fetchall()
    category_totals = {r["category"]: int(r["total_qty"] or 0) for r in summary_rows}
    return {
        "supplies": items,
        "categories": list(SUPPLY_CATEGORIES),
        "category_totals": category_totals,
    }


def _assert_supply_permission(user: dict, supplier_id: int) -> None:
    if user["role"] == "Admin":
        return
    if user["role"] == "Supplier":
        # Allow supplier role to manage their assigned depot (or depot 1 if unassigned)
        allowed_depot = user.get("supplier_id") or 1
        if supplier_id != allowed_depot:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Suppliers can only modify inventory at their assigned depot.",
            )
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only Admin or Supplier roles can modify supplies.",
    )


@router.post("/supplies", status_code=status.HTTP_201_CREATED)
def create_supply(
    payload: SupplyCreate,
    user: dict = Depends(require_roles("Admin", "Supplier")),
) -> dict:
    if payload.category not in SUPPLY_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {', '.join(SUPPLY_CATEGORIES)}")
    _assert_supply_permission(user, payload.supplier_id)
    now_iso = utc_now_iso()
    with get_db() as conn:
        sup = conn.execute("SELECT id, name FROM suppliers WHERE id = ?", (payload.supplier_id,)).fetchone()
        if not sup:
            raise HTTPException(status_code=404, detail="Supplier depot not found")
        cur = conn.execute(
            """
            INSERT INTO supplies (supplier_id, category, item_name, quantity, unit, min_threshold, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.supplier_id,
                payload.category,
                payload.item_name.strip(),
                payload.quantity,
                payload.unit.strip(),
                payload.min_threshold,
                now_iso,
            ),
        )
        if payload.quantity <= payload.min_threshold:
            create_notification(
                conn,
                "Low Stock",
                "Warning",
                f"Low Stock Warning: {payload.item_name}",
                f"{sup['name']} has only {payload.quantity} {payload.unit} (threshold {payload.min_threshold}).",
                cur.lastrowid,
            )
        row = conn.execute(
            """
            SELECT s.*, sup.name AS supplier_name, sup.region AS supplier_region
            FROM supplies s JOIN suppliers sup ON sup.id = s.supplier_id
            WHERE s.id = ?
            """,
            (cur.lastrowid,),
        ).fetchone()
    return {"supply": dict(row)}


@router.patch("/supplies/{supply_id}")
def update_supply(
    supply_id: int,
    payload: SupplyUpdate,
    user: dict = Depends(require_roles("Admin", "Supplier")),
) -> dict:
    with get_db() as conn:
        existing = conn.execute(
            """
            SELECT s.*, sup.name AS supplier_name
            FROM supplies s JOIN suppliers sup ON sup.id = s.supplier_id
            WHERE s.id = ?
            """,
            (supply_id,),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Supply item not found")
        _assert_supply_permission(user, int(existing["supplier_id"]))

        new_cat = payload.category or existing["category"]
        if new_cat not in SUPPLY_CATEGORIES:
            raise HTTPException(status_code=400, detail="Invalid supply category")
        new_name = payload.item_name.strip() if payload.item_name else existing["item_name"]
        new_qty = payload.quantity if payload.quantity is not None else existing["quantity"]
        new_unit = payload.unit.strip() if payload.unit else existing["unit"]
        new_thresh = payload.min_threshold if payload.min_threshold is not None else existing["min_threshold"]

        conn.execute(
            """
            UPDATE supplies
            SET category = ?, item_name = ?, quantity = ?, unit = ?, min_threshold = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_cat, new_name, new_qty, new_unit, new_thresh, utc_now_iso(), supply_id),
        )
        if new_qty <= new_thresh:
            create_notification(
                conn,
                "Low Stock",
                "Warning",
                f"Low Stock Warning: {new_name}",
                f"{existing['supplier_name']} stock updated to {new_qty} {new_unit} (below threshold {new_thresh}).",
                supply_id,
            )
        updated = conn.execute(
            """
            SELECT s.*, sup.name AS supplier_name, sup.region AS supplier_region
            FROM supplies s JOIN suppliers sup ON sup.id = s.supplier_id
            WHERE s.id = ?
            """,
            (supply_id,),
        ).fetchone()
    return {"supply": dict(updated)}


@router.delete("/supplies/{supply_id}")
def delete_supply(
    supply_id: int,
    user: dict = Depends(require_roles("Admin", "Supplier")),
) -> dict:
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM supplies WHERE id = ?", (supply_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Supply item not found")
        _assert_supply_permission(user, int(existing["supplier_id"]))
        conn.execute("DELETE FROM supplies WHERE id = ?", (supply_id,))
    return {"deleted": True}
