"""Live weather monitoring via Open-Meteo / OpenWeatherMap with labeled fallback."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import httpx

from ..config import OPENWEATHER_API_KEY

MONITORED_ZONES: list[dict[str, Any]] = [
    {"id": "kochi", "name": "Kochi / Ernakulam Coast", "latitude": 9.9312, "longitude": 76.2673},
    {"id": "kuttanad", "name": "Kuttanad / Alappuzha Basin", "latitude": 9.4244, "longitude": 76.4388},
    {"id": "idukki", "name": "Idukki / Munnar High Range", "latitude": 10.0110, "longitude": 76.9495},
    {"id": "thrissur", "name": "Thrissur Central Corridor", "latitude": 10.5276, "longitude": 76.2144},
    {"id": "kottayam", "name": "Kottayam / Meenachil Basin", "latitude": 9.5916, "longitude": 76.5222},
]

_SIMULATED_PROFILES: dict[str, dict[str, Any]] = {
    "kochi": {
        "temperature_c": 26.8,
        "rainfall_mm": 18.4,
        "wind_kmh": 34.0,
        "humidity": 89,
        "condition": "Heavy Monsoon Squall",
    },
    "kuttanad": {
        "temperature_c": 25.9,
        "rainfall_mm": 42.6,
        "wind_kmh": 38.5,
        "humidity": 94,
        "condition": "Severe Flood Rainfall",
    },
    "idukki": {
        "temperature_c": 18.4,
        "rainfall_mm": 48.2,
        "wind_kmh": 44.0,
        "humidity": 96,
        "condition": "Mountain Storm & Landslide Alert",
    },
    "thrissur": {
        "temperature_c": 27.5,
        "rainfall_mm": 11.2,
        "wind_kmh": 22.0,
        "humidity": 82,
        "condition": "Moderate Rain Showers",
    },
    "kottayam": {
        "temperature_c": 26.2,
        "rainfall_mm": 21.5,
        "wind_kmh": 26.0,
        "humidity": 87,
        "condition": "Persistent Downpour",
    },
}

_WEATHER_CACHE: dict[str, Any] = {"timestamp": 0.0, "data": None}
CACHE_TTL_SECONDS = 180


def _classify_weather_risk(rainfall_mm: float, wind_kmh: float) -> tuple[str, list[str]]:
    alerts: list[str] = []
    if rainfall_mm >= 35 or wind_kmh >= 50:
        risk = "Severe"
        if rainfall_mm >= 35:
            alerts.append("Flash Flood Warning: Extreme hourly/3h rainfall intensity.")
        if wind_kmh >= 50:
            alerts.append("Storm Gale Warning: Dangerous crosswinds for relief convoys.")
    elif rainfall_mm >= 15 or wind_kmh >= 32:
        risk = "High"
        if rainfall_mm >= 15:
            alerts.append("Flood Watch: Rising water levels in low-lying river basins.")
        if wind_kmh >= 32:
            alerts.append("Coastal Squall Advisory: Secure tarpaulins and high-profile trucks.")
    elif rainfall_mm >= 5 or wind_kmh >= 20:
        risk = "Moderate"
        alerts.append("Rain Advisory: Reduced road visibility and slick mountain passes.")
    else:
        risk = "Low"
    return risk, alerts


def _wmo_code_to_text(code: int) -> str:
    if code in (0, 1):
        return "Clear / Mostly Clear"
    if code in (2, 3):
        return "Overcast Skies"
    if code in (45, 48):
        return "Dense Fog"
    if code in (51, 53, 55, 61, 63):
        return "Moderate Rain"
    if code in (65, 80, 81, 82):
        return "Heavy Downpour"
    if code in (95, 96, 99):
        return "Thunderstorm & Squall"
    return "Monsoon Showers"


def _fetch_open_meteo(zone: dict[str, Any]) -> dict[str, Any]:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": zone["latitude"],
        "longitude": zone["longitude"],
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,wind_speed_10m",
        "timezone": "auto",
    }
    with httpx.Client(timeout=4.0) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()

    cur = payload.get("current", {})
    temp = float(cur.get("temperature_2m", 27.0))
    rain = float(cur.get("rain", cur.get("precipitation", 0.0)))
    wind = float(cur.get("wind_speed_10m", 15.0))
    humidity = int(cur.get("relative_humidity_2m", 80))
    code = int(cur.get("weather_code", 61))
    risk, alerts = _classify_weather_risk(rain, wind)

    return {
        "id": zone["id"],
        "name": zone["name"],
        "latitude": zone["latitude"],
        "longitude": zone["longitude"],
        "temperature_c": round(temp, 1),
        "rainfall_mm": round(rain, 1),
        "wind_kmh": round(wind, 1),
        "humidity": humidity,
        "condition": _wmo_code_to_text(code),
        "risk_level": risk,
        "alerts": alerts,
        "data_source": "Live API (Open-Meteo)",
        "is_simulated": False,
    }


def _fetch_openweather(zone: dict[str, Any]) -> dict[str, Any]:
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "lat": zone["latitude"],
        "lon": zone["longitude"],
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
    }
    with httpx.Client(timeout=4.0) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    temp = float(data["main"]["temp"])
    humidity = int(data["main"]["humidity"])
    wind_kmh = float(data.get("wind", {}).get("speed", 4.0)) * 3.6
    rain = float(data.get("rain", {}).get("1h", 0.0))
    condition = str(data.get("weather", [{}])[0].get("description", "Cloudy")).title()
    risk, alerts = _classify_weather_risk(rain, wind_kmh)

    return {
        "id": zone["id"],
        "name": zone["name"],
        "latitude": zone["latitude"],
        "longitude": zone["longitude"],
        "temperature_c": round(temp, 1),
        "rainfall_mm": round(rain, 1),
        "wind_kmh": round(wind_kmh, 1),
        "humidity": humidity,
        "condition": condition,
        "risk_level": risk,
        "alerts": alerts,
        "data_source": "Live API (OpenWeatherMap)",
        "is_simulated": False,
    }


def _simulated_zone(zone: dict[str, Any]) -> dict[str, Any]:
    prof = _SIMULATED_PROFILES[zone["id"]]
    risk, alerts = _classify_weather_risk(prof["rainfall_mm"], prof["wind_kmh"])
    return {
        "id": zone["id"],
        "name": zone["name"],
        "latitude": zone["latitude"],
        "longitude": zone["longitude"],
        "temperature_c": prof["temperature_c"],
        "rainfall_mm": prof["rainfall_mm"],
        "wind_kmh": prof["wind_kmh"],
        "humidity": prof["humidity"],
        "condition": prof["condition"],
        "risk_level": risk,
        "alerts": alerts,
        "data_source": "Simulated Weather (Offline Fallback)",
        "is_simulated": True,
    }


def get_weather_snapshot(force_refresh: bool = False) -> dict[str, Any]:
    """Fetch live weather for monitored zones, falling back cleanly to labeled simulated data."""
    now = time.time()
    if (
        not force_refresh
        and _WEATHER_CACHE["data"] is not None
        and (now - _WEATHER_CACHE["timestamp"]) < CACHE_TTL_SECONDS
    ):
        return _WEATHER_CACHE["data"]

    zones: list[dict[str, Any]] = []
    live_count = 0

    for zone in MONITORED_ZONES:
        try:
            if OPENWEATHER_API_KEY:
                item = _fetch_openweather(zone)
            else:
                item = _fetch_open_meteo(zone)
            live_count += 1
        except Exception:
            item = _simulated_zone(zone)
        zones.append(item)

    high_risk = [z for z in zones if z["risk_level"] in ("High", "Severe")]
    all_alerts = [
        {"zone": z["name"], "risk_level": z["risk_level"], "message": msg}
        for z in zones
        for msg in z["alerts"]
    ]

    snapshot = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_summary": (
            zones[0]["data_source"]
            if live_count == len(zones)
            else "Simulated Weather (Offline Fallback)"
            if live_count == 0
            else "Mixed Live API & Simulated Fallback"
        ),
        "is_simulated": live_count < len(zones),
        "high_risk_count": len(high_risk),
        "zones": zones,
        "alerts": all_alerts,
    }
    _WEATHER_CACHE["timestamp"] = now
    _WEATHER_CACHE["data"] = snapshot
    return snapshot
