"""Geospatial distance, hazard avoidance, and safe route computation."""

from __future__ import annotations

import math
from typing import Any


EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    rlat1, rlon1, rlat2, rlon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def _segment_midpoint(p1: list[float], p2: list[float]) -> list[float]:
    return [(p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0]


def _point_to_segment_distance_km(
    p: tuple[float, float], a: list[float], b: list[float]
) -> float:
    """Approximate minimum distance in km from point p to line segment a-b."""
    # Equirectangular local projection around segment midpoint
    mid_lat = math.radians((a[0] + b[0]) / 2.0)
    kx = 111.32 * math.cos(mid_lat)
    ky = 110.574

    ax, ay = a[1] * kx, a[0] * ky
    bx, by = b[1] * kx, b[0] * ky
    px, py = p[1] * kx, p[0] * ky

    dx, dy = bx - ax, by - ay
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def compute_safe_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    hazards: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Compute a multi-waypoint safe delivery path from origin to destination
    that steers clear of active hazards and blocked road corridors.
    """
    waypoints: list[list[float]] = [
        [round(origin[0], 5), round(origin[1], 5)],
        [round(destination[0], 5), round(destination[1], 5)],
    ]
    avoided_hazards: list[str] = []

    active_hazards = [h for h in hazards if h.get("active", 1)]

    # Iteratively insert perpendicular detour waypoints for any intersecting hazard
    for hazard in active_hazards:
        h_coord = (float(hazard["latitude"]), float(hazard["longitude"]))
        buffer_km = float(hazard.get("radius_km", 3.0)) + 1.2
        new_waypoints: list[list[float]] = [waypoints[0]]
        bypassed_this = False

        for i in range(len(waypoints) - 1):
            seg_a = waypoints[i]
            seg_b = waypoints[i + 1]
            dist = _point_to_segment_distance_km(h_coord, seg_a, seg_b)
            if dist < buffer_km:
                bypassed_this = True
                mid = _segment_midpoint(seg_a, seg_b)
                dlat = seg_b[0] - seg_a[0]
                dlng = seg_b[1] - seg_a[1]
                norm = math.hypot(dlat, dlng) or 1.0
                # Choose perpendicular direction pushing away from hazard center
                perp1 = [-dlng / norm, dlat / norm]
                perp2 = [dlng / norm, -dlat / norm]
                offset_deg = max(0.035, (buffer_km + 1.5) / 111.0)
                cand1 = [mid[0] + perp1[0] * offset_deg, mid[1] + perp1[1] * offset_deg]
                cand2 = [mid[0] + perp2[0] * offset_deg, mid[1] + perp2[1] * offset_deg]
                d1 = haversine_km(cand1[0], cand1[1], h_coord[0], h_coord[1])
                d2 = haversine_km(cand2[0], cand2[1], h_coord[0], h_coord[1])
                chosen = cand1 if d1 >= d2 else cand2
                new_waypoints.append([round(chosen[0], 5), round(chosen[1], 5)])
            new_waypoints.append(seg_b)

        waypoints = new_waypoints
        if bypassed_this:
            avoided_hazards.append(str(hazard["name"]))

    # Ensure at least 4 smooth waypoints for realistic vehicle GPS progression
    if len(waypoints) == 2:
        p0, p1 = waypoints[0], waypoints[1]
        waypoints = [
            p0,
            [round(p0[0] + (p1[0] - p0[0]) * 0.33, 5), round(p0[1] + (p1[1] - p0[1]) * 0.33, 5)],
            [round(p0[0] + (p1[0] - p0[0]) * 0.67, 5), round(p0[1] + (p1[1] - p0[1]) * 0.67, 5)],
            p1,
        ]

    total_km = 0.0
    for i in range(len(waypoints) - 1):
        total_km += haversine_km(
            waypoints[i][0], waypoints[i][1], waypoints[i + 1][0], waypoints[i + 1][1]
        )

    # Relief convoy average speed ~36 km/h in disaster conditions
    eta_minutes = max(12, int(round((total_km / 36.0) * 60)))

    return {
        "waypoints": waypoints,
        "distance_km": round(total_km, 2),
        "eta_minutes": eta_minutes,
        "avoided_hazards": avoided_hazards,
        "is_detour": len(avoided_hazards) > 0,
    }
