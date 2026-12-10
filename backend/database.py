"""SQLite database initialization, connection management, and realistic demo seeding."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator

import bcrypt

from .config import DATABASE_PATH


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_INITIALIZED_DB_PATH: str | None = None


def _open_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DATABASE_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row factory and foreign keys enabled."""
    global _INITIALIZED_DB_PATH
    resolved_path = str(DATABASE_PATH.resolve())
    if _INITIALIZED_DB_PATH != resolved_path or not DATABASE_PATH.exists():
        init_db()
        _INITIALIZED_DB_PATH = resolved_path
    conn = _open_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_notification(
    conn: sqlite3.Connection,
    category: str,
    severity: str,
    title: str,
    message: str,
    related_id: int | None = None,
) -> None:
    """Insert a notification record inside an existing transaction."""
    conn.execute(
        """
        INSERT INTO notifications (category, severity, title, message, related_id, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, 0, ?)
        """,
        (category, severity, title, message, related_id, utc_now_iso()),
    )


def init_db() -> None:
    """Create database tables if missing and seed initial demonstration data."""
    conn = _open_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS suppliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                region TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                contact_phone TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Operational'
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('Admin', 'Supplier', 'Relief Worker')),
                supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS supplies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
                category TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                unit TEXT NOT NULL DEFAULT 'units',
                min_threshold INTEGER NOT NULL DEFAULT 50,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS emergencies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requester_name TEXT NOT NULL,
                location_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                emergency_type TEXT NOT NULL,
                people_affected INTEGER NOT NULL,
                required_supplies_json TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High', 'Critical')),
                ai_priority_reason TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Allocated', 'In Progress', 'Resolved')),
                created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS hazards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                hazard_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                radius_km REAL NOT NULL DEFAULT 3.0,
                description TEXT NOT NULL DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_code TEXT NOT NULL UNIQUE,
                driver_name TEXT NOT NULL,
                vehicle_type TEXT NOT NULL,
                capacity_units INTEGER NOT NULL,
                current_lat REAL NOT NULL,
                current_lng REAL NOT NULL,
                location_label TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Pending', 'In Transit', 'Delivered')),
                assigned_emergency_id INTEGER REFERENCES emergencies(id) ON DELETE SET NULL,
                route_json TEXT NOT NULL DEFAULT '[]',
                route_step INTEGER NOT NULL DEFAULT 0,
                eta_minutes INTEGER NOT NULL DEFAULT 0,
                is_simulated_gps INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS allocations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emergency_id INTEGER NOT NULL REFERENCES emergencies(id) ON DELETE CASCADE,
                supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
                vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
                allocated_items_json TEXT NOT NULL,
                route_json TEXT NOT NULL,
                distance_km REAL NOT NULL,
                eta_minutes INTEGER NOT NULL,
                ai_reasoning TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Pending Approval', 'Approved', 'Rejected', 'Completed')),
                approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                decision_notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS agent_states (
                agent_name TEXT PRIMARY KEY,
                role_title TEXT NOT NULL,
                status TEXT NOT NULL,
                current_task TEXT NOT NULL,
                last_run_at TEXT NOT NULL,
                metrics_json TEXT NOT NULL DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'INFO',
                message TEXT NOT NULL,
                emergency_id INTEGER,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                related_id INTEGER,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS daily_operations (
                op_date TEXT PRIMARY KEY,
                requests_received INTEGER NOT NULL,
                deliveries_completed INTEGER NOT NULL,
                supplies_distributed INTEGER NOT NULL
            );
            """
        )

        existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            _seed_data(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _seed_data(conn: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Suppliers across Central Kerala Disaster Relief Corridor
    suppliers = [
        ("Kochi Port Relief Depot", "Ernakulam / Kochi", 9.9674, 76.2673, "+91-484-2660101", "Operational"),
        ("Thrissur Central Logistics Hub", "Thrissur", 10.5276, 76.2144, "+91-487-2320445", "Operational"),
        ("Kottayam Medical & Supply Base", "Kottayam", 9.5916, 76.5222, "+91-481-2560912", "Operational"),
        ("Palakkad Regional Reserve", "Palakkad", 10.7867, 76.6548, "+91-491-2540778", "Operational"),
    ]
    conn.executemany(
        """
        INSERT INTO suppliers (name, region, latitude, longitude, contact_phone, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        suppliers,
    )

    # 2. Demo Users (Admin, Supplier, Relief Worker)
    demo_pw = bcrypt.hashpw(b"rescue123", bcrypt.gensalt()).decode("utf-8")
    users = [
        ("Commander Arjun Nair", "admin@rescuenet.ai", demo_pw, "Admin", None, now_iso),
        ("Meera Krishnan (Kochi Depot)", "supplier@rescuenet.ai", demo_pw, "Supplier", 1, now_iso),
        ("Rahul Menon (Field Ops)", "worker@rescuenet.ai", demo_pw, "Relief Worker", None, now_iso),
    ]
    conn.executemany(
        """
        INSERT INTO users (name, email, password_hash, role, supplier_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        users,
    )

    # 3. Supplies across all 7 required categories
    supplies = [
        # Supplier 1: Kochi Port Relief Depot
        (1, "Food packets", "Ready-to-Eat Meal Kits", 1200, "packets", 300, now_iso),
        (1, "Drinking water", "Purified 5L Water Cans", 950, "cans", 250, now_iso),
        (1, "Medicines", "Antibiotic & ORS Packs", 420, "boxes", 100, now_iso),
        (1, "First-aid kits", "Trauma First-Aid Kits", 260, "kits", 80, now_iso),
        (1, "Blankets", "Thermal Wool Blankets", 640, "pieces", 150, now_iso),
        (1, "Clothes", "Dry Weather Relief Apparel", 520, "sets", 120, now_iso),
        (1, "Emergency equipment", "Solar Lanterns & Life Jackets", 110, "units", 60, now_iso),
        # Supplier 2: Thrissur Central Logistics Hub
        (2, "Food packets", "High-Energy Ration Packs", 850, "packets", 200, now_iso),
        (2, "Drinking water", "Bottled Water Cases (12L)", 700, "cases", 200, now_iso),
        (2, "Medicines", "Insulin & Fever Relief Kits", 65, "boxes", 100, now_iso),  # Low stock warning!
        (2, "First-aid kits", "Field Burn & Wound Kits", 180, "kits", 60, now_iso),
        (2, "Blankets", "Waterproof Thermal Blankets", 410, "pieces", 100, now_iso),
        (2, "Clothes", "Rain Ponchos & Dry Sets", 390, "sets", 100, now_iso),
        (2, "Emergency equipment", "Inflatable Dinghies & Pumps", 42, "units", 50, now_iso),  # Low stock warning!
        # Supplier 3: Kottayam Medical & Supply Base
        (3, "Food packets", "Family Dry Ration Kits", 680, "packets", 180, now_iso),
        (3, "Drinking water", "Chlorine-Treated Water Drums", 540, "cans", 150, now_iso),
        (3, "Medicines", "Waterborne Disease Med Kits", 510, "boxes", 120, now_iso),
        (3, "First-aid kits", "Emergency Paramedic Kits", 310, "kits", 75, now_iso),
        (3, "Blankets", "Compact Foil & Wool Blankets", 350, "pieces", 100, now_iso),
        (3, "Clothes", "Children & Adult Relief Packs", 290, "sets", 90, now_iso),
        (3, "Emergency equipment", "Portable Generators & Ropes", 78, "units", 30, now_iso),
        # Supplier 4: Palakkad Regional Reserve
        (4, "Food packets", "Bulk Grain & Ready Meals", 1400, "packets", 300, now_iso),
        (4, "Drinking water", "20L Dispenser Water Jars", 1100, "jars", 250, now_iso),
        (4, "Medicines", "General Emergency Med Crates", 320, "boxes", 80, now_iso),
        (4, "Blankets", "Heavy Relief Blankets", 580, "pieces", 120, now_iso),
        (4, "Emergency equipment", "Satellite Radios & Torches", 95, "units", 25, now_iso),
    ]
    conn.executemany(
        """
        INSERT INTO supplies (supplier_id, category, item_name, quantity, unit, min_threshold, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        supplies,
    )

    # 4. Active Emergencies
    emergencies = [
        (
            "Kuttanad Block Relief Centre",
            "Kuttanad Lower Basin, Alappuzha",
            9.4244,
            76.4388,
            "Flood",
            480,
            json.dumps({"Food packets": 240, "Drinking water": 220, "Medicines": 80, "Emergency equipment": 25}),
            "Severe backwater breach submerged 14 wards; boat & dry ration support urgently needed.",
            "Critical",
            "High affected headcount (480) + active Flood emergency + waterborne risk.",
            "Allocated",
            3,
            (now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            "Aluva Periyar Bank Shelter",
            "Aluva East Camp, Ernakulam",
            10.1004,
            76.3570,
            "Flood",
            310,
            json.dumps({"Food packets": 180, "Drinking water": 160, "Blankets": 140, "First-aid kits": 45}),
            "Rising Periyar river water forced evacuation of riverside settlements.",
            "High",
            "310 displaced residents in active Flood shelter needing immediate rations and blankets.",
            "Pending",
            3,
            (now - timedelta(hours=1, minutes=45)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            "Munnar Foothill Rescue Camp",
            "Adimali - Munnar Corridor, Idukki",
            10.0110,
            76.9495,
            "Landslide",
            220,
            json.dumps({"Medicines": 90, "First-aid kits": 60, "Blankets": 160, "Emergency equipment": 30}),
            "Hillside mudslide cut off main approach road; trauma kits and thermal blankets requested.",
            "Critical",
            "Landslide isolation + 220 affected + high-altitude cold exposure risk.",
            "In Progress",
            3,
            (now - timedelta(hours=4, minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            "Cherthala Coastal Cyclone Camp",
            "Cherthala Coast, Alappuzha",
            9.6836,
            76.3358,
            "Cyclone/Storm",
            165,
            json.dumps({"Food packets": 120, "Drinking water": 110, "Clothes": 100}),
            "High tidal surge and squall damaged coastal fisherfolk homes.",
            "Medium",
            "165 people sheltered; coastal squall advisory active.",
            "Pending",
            3,
            (now - timedelta(minutes=50)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            "Chalakudy Medical Outpost",
            "Chalakudy Town, Thrissur",
            10.3070,
            76.3340,
            "Medical Crisis",
            95,
            json.dumps({"Medicines": 50, "Drinking water": 80, "First-aid kits": 35}),
            "Post-flood clinic supply replenishment completed successfully.",
            "Medium",
            "95 patients at field clinic requiring medical replenishment.",
            "Resolved",
            3,
            (now - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
    ]
    conn.executemany(
        """
        INSERT INTO emergencies (
            requester_name, location_name, latitude, longitude, emergency_type,
            people_affected, required_supplies_json, description, priority,
            ai_priority_reason, status, created_by, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        emergencies,
    )

    # 5. Hazards & Blocked Roads
    hazards = [
        (
            "NH-66 Aroor-Thuravoor Flooded Stretch",
            "Flood Zone",
            "Critical",
            9.8120,
            76.3080,
            3.2,
            "Knee-deep tidal flooding blocking heavy axle vehicles along NH-66.",
            1,
            now_iso,
        ),
        (
            "Neriamangalam-Adimali Landslide Block",
            "Blocked Road",
            "Critical",
            10.0480,
            76.7850,
            2.8,
            "Highway blocked by fallen boulders and mudslide debris; detour via Kothamangalam south ridge.",
            1,
            now_iso,
        ),
        (
            "Aluva-Munnar Bridge Structural Alert",
            "Bridge Out",
            "High",
            10.0950,
            76.4320,
            2.2,
            "High river current; bridge closed to relief convoys over 5 tons.",
            1,
            now_iso,
        ),
        (
            "AC Road Kuttanad Submersion",
            "Flood Zone",
            "High",
            9.4850,
            76.4100,
            3.5,
            "Alappuzha-Changanassery link submerged; use eastern Kottayam-Thiruvalla high-ground corridor.",
            1,
            now_iso,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO hazards (name, hazard_type, severity, latitude, longitude, radius_km, description, active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        hazards,
    )

    # 6. Vehicles with realistic waypoints & simulated GPS tags
    route_kuttanad = [
        [9.5916, 76.5222],  # Kottayam depot
        [9.5320, 76.5310],  # High-ground eastern detour
        [9.4710, 76.4890],  # Changanassery bypass
        [9.4244, 76.4388],  # Kuttanad Relief Centre
    ]
    route_munnar = [
        [9.9674, 76.2673],  # Kochi depot
        [9.9850, 76.4800],  # Muvattupuzha corridor
        [9.9520, 76.7650],  # Thodupuzha southern detour avoiding Neriamangalam landslide
        [10.0110, 76.9495], # Adimali - Munnar Camp
    ]
    vehicles = [
        ("RN-TRK-101", "Vikram Das", "4x4 Relief Truck", 800, 9.5320, 76.5310, "Changanassery Bypass (En Route)", "In Transit", 1, json.dumps(route_kuttanad), 1, 28, 1, now_iso),
        ("RN-MED-204", "Anitha Joseph", "Medical Cold-Chain Van", 450, 9.9850, 76.4800, "Muvattupuzha Detour (En Route)", "In Transit", 3, json.dumps(route_munnar), 1, 42, 1, now_iso),
        ("RN-TRK-108", "Suresh Babu", "Heavy Cargo Carrier", 1200, 9.9674, 76.2673, "Kochi Port Relief Depot", "Pending", None, "[]", 0, 0, 1, now_iso),
        ("RN-AMB-302", "Nikhil Varma", "All-Terrain Rescue SUV", 350, 10.5276, 76.2144, "Thrissur Central Hub", "Pending", None, "[]", 0, 0, 1, now_iso),
        ("RN-TRK-115", "Fathima Beevi", "Water Tanker Convoy", 950, 9.5916, 76.5222, "Kottayam Supply Base", "Pending", None, "[]", 0, 0, 1, now_iso),
        ("RN-VAN-401", "Deepak Kumar", "Rapid Response Van", 400, 10.3070, 76.3340, "Chalakudy Medical Outpost", "Delivered", 5, "[]", 0, 0, 1, (now - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")),
    ]
    conn.executemany(
        """
        INSERT INTO vehicles (
            vehicle_code, driver_name, vehicle_type, capacity_units,
            current_lat, current_lng, location_label, status,
            assigned_emergency_id, route_json, route_step, eta_minutes,
            is_simulated_gps, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        vehicles,
    )

    # 7. Allocations (1 Approved/In Transit, 1 Pending Admin Approval, 1 Completed)
    route_aluva = [
        [9.9674, 76.2673],
        [10.0250, 76.3120],
        [10.0680, 76.3350],
        [10.1004, 76.3570],
    ]
    allocations = [
        (
            1,
            3,
            1,
            json.dumps({"Food packets": 240, "Drinking water": 220, "Medicines": 80, "Emergency equipment": 25}),
            json.dumps(route_kuttanad),
            24.6,
            28,
            "Supply Agent matched Kottayam Base (24.6 km). Route Agent bypassed AC Road Flood Zone via Changanassery Eastern Detour.",
            "Approved",
            1,
            "Approved for immediate dispatch via eastern high-ground corridor.",
            (now - timedelta(hours=2, minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            2,
            1,
            3,
            json.dumps({"Food packets": 180, "Drinking water": 160, "Blankets": 140, "First-aid kits": 45}),
            json.dumps(route_aluva),
            18.4,
            34,
            "Emergency Agent rated Aluva Shelter High (310 people). Supply Agent verified 100% stock at Kochi Port Depot. Route Agent cleared Edappally bypass avoiding Aluva-Munnar Bridge closure.",
            "Pending Approval",
            None,
            "",
            (now - timedelta(minutes=35)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            (now - timedelta(minutes=35)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
        (
            5,
            2,
            6,
            json.dumps({"Medicines": 50, "Drinking water": 80, "First-aid kits": 35}),
            json.dumps([[10.5276, 76.2144], [10.4120, 76.2780], [10.3070, 76.3340]]),
            28.1,
            40,
            "Dispatched from Thrissur Hub; confirmed delivered to Chalakudy Medical Outpost.",
            "Completed",
            1,
            "Delivery verified by field outpost.",
            (now - timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            (now - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
    ]
    conn.executemany(
        """
        INSERT INTO allocations (
            emergency_id, supplier_id, vehicle_id, allocated_items_json, route_json,
            distance_km, eta_minutes, ai_reasoning, status, approved_by,
            decision_notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        allocations,
    )

    # 8. Agent States & Activity Logs
    agents = [
        ("Weather Agent", "Meteorological & Hazard Monitor", "Alert", "Monitoring heavy monsoon cells over Ernakulam & Idukki", now_iso, json.dumps({"high_risk_zones": 2, "source": "Open-Meteo / Fallback"})),
        ("Supply Agent", "Inventory & Depot Matcher", "Active", "Flagged 2 low-stock items at Thrissur Hub; verified Kochi reserves", now_iso, json.dumps({"low_stock_alerts": 2, "depots_online": 4})),
        ("Route Agent", "Hazard-Aware Path Planner", "Active", "Calculated 2 active safe detour corridors bypassing 4 hazards", now_iso, json.dumps({"active_hazards": 4, "routes_computed": 3})),
        ("Vehicle Agent", "Fleet & Simulated GPS Tracker", "Active", "Tracking 2 vehicles In Transit (Simulated GPS) and 3 Standby", now_iso, json.dumps({"in_transit": 2, "standby": 3})),
        ("Emergency Agent", "Triage & Priority Classifier", "Active", "Classified 5 emergencies (2 Critical, 1 High, 2 Medium)", now_iso, json.dumps({"critical_count": 2, "pending_triage": 1})),
        ("Coordinator Agent", "Multi-Agent Orchestrator", "Coordinating", "Awaiting Admin approval for Aluva Shelter dispatch #2", now_iso, json.dumps({"pending_approvals": 1, "active_cycles": 4})),
    ]
    conn.executemany(
        """
        INSERT INTO agent_states (agent_name, role_title, status, current_task, last_run_at, metrics_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        agents,
    )

    logs = [
        ("Weather Agent", "WARN", "Heavy rainfall advisory detected across Kuttanad & Idukki ridges; elevated landslide and flash-flood risk.", 1, (now - timedelta(minutes=42)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Emergency Agent", "ALERT", "Prioritized Aluva Periyar Bank Shelter as HIGH (310 affected, rising flood waters).", 2, (now - timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Supply Agent", "WARN", "Low stock detected at Thrissur Hub: Insulin & Fever Relief Kits (65 < threshold 100) and Inflatable Dinghies (42 < 50).", None, (now - timedelta(minutes=38)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Route Agent", "INFO", "Computed safe detour from Kochi Port Depot to Aluva Shelter (18.4 km, ETA 34m) avoiding Aluva-Munnar Bridge closure.", 2, (now - timedelta(minutes=36)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Vehicle Agent", "INFO", "Reserved RN-TRK-108 (Heavy Cargo Carrier) at Kochi Port Depot for Aluva Shelter proposal.", 2, (now - timedelta(minutes=35)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Coordinator Agent", "INFO", "Allocation #2 queued for Administrator approval before dispatch release.", 2, (now - timedelta(minutes=34)).strftime("%Y-%m-%dT%H:%M:%SZ")),
    ]
    conn.executemany(
        "INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at) VALUES (?, ?, ?, ?, ?)",
        logs,
    )

    # 9. Notifications
    notifications = [
        ("Emergency Alert", "Critical", "Critical Flood & Landslide Zones Active", "Kuttanad Lower Basin (480 affected) and Munnar Corridor (220 affected) require ongoing priority relief.", 1, 0, (now - timedelta(minutes=55)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("New Request", "High", "New Relief Request: Cherthala Coastal Camp", "165 people sheltered requesting Food packets, Water, and Clothes. Awaiting AI allocation.", 4, 0, (now - timedelta(minutes=50)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Low Stock", "Warning", "Low Inventory Warning at Thrissur Hub", "Insulin & Fever Relief Kits (65 left) and Inflatable Dinghies (42 left) fell below safety thresholds.", None, 0, (now - timedelta(minutes=38)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Approval Required", "High", "AI Dispatch Proposal #2 Ready for Admin", "Coordinator Agent proposes dispatching RN-TRK-108 from Kochi Depot to Aluva Shelter.", 2, 0, (now - timedelta(minutes=34)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Vehicle Update", "Info", "Convoy RN-TRK-101 En Route to Kuttanad", "Simulated GPS update: passing Changanassery Eastern Bypass, ETA 28 mins.", 1, 1, (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")),
        ("Delivery Complete", "Success", "Delivery Completed at Chalakudy Outpost", "RN-VAN-401 successfully delivered 165 medical and water supply units.", 5, 1, (now - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")),
    ]
    conn.executemany(
        """
        INSERT INTO notifications (category, severity, title, message, related_id, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        notifications,
    )

    # 10. 7-Day Daily Relief Operations History
    daily_rows = [
        ((now - timedelta(days=6)).strftime("%Y-%m-%d"), 4, 3, 980),
        ((now - timedelta(days=5)).strftime("%Y-%m-%d"), 6, 5, 1420),
        ((now - timedelta(days=4)).strftime("%Y-%m-%d"), 5, 4, 1250),
        ((now - timedelta(days=3)).strftime("%Y-%m-%d"), 8, 6, 2110),
        ((now - timedelta(days=2)).strftime("%Y-%m-%d"), 7, 7, 2490),
        ((now - timedelta(days=1)).strftime("%Y-%m-%d"), 9, 6, 2340),
        (now.strftime("%Y-%m-%d"), 5, 2, 1650),
    ]
    conn.executemany(
        """
        INSERT INTO daily_operations (op_date, requests_received, deliveries_completed, supplies_distributed)
        VALUES (?, ?, ?, ?)
        """,
        daily_rows,
    )
