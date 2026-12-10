"""Pydantic request and response schemas."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


RoleType = Literal["Admin", "Supplier", "Relief Worker"]
PriorityType = Literal["Low", "Medium", "High", "Critical"]
VehicleStatusType = Literal["Pending", "In Transit", "Delivered"]


class LoginRequest(BaseModel):
    email: str = Field(min_length=4, max_length=120)
    password: str = Field(min_length=1, max_length=100)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=100)
    role: RoleType = "Relief Worker"
    supplier_id: int | None = None


class SupplyCreate(BaseModel):
    supplier_id: int
    category: str
    item_name: str = Field(min_length=2, max_length=120)
    quantity: int = Field(ge=0)
    unit: str = Field(default="units", min_length=1, max_length=30)
    min_threshold: int = Field(default=50, ge=0)


class SupplyUpdate(BaseModel):
    category: str | None = None
    item_name: str | None = None
    quantity: int | None = Field(default=None, ge=0)
    unit: str | None = None
    min_threshold: int | None = Field(default=None, ge=0)


class EmergencyCreate(BaseModel):
    requester_name: str = Field(min_length=2, max_length=120)
    location_name: str = Field(min_length=2, max_length=140)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    emergency_type: str = Field(min_length=2, max_length=60)
    people_affected: int = Field(ge=1)
    required_supplies: dict[str, int]
    description: str = Field(default="", max_length=600)
    priority_override: PriorityType | None = None


class EmergencyStatusUpdate(BaseModel):
    status: Literal["Pending", "Allocated", "In Progress", "Resolved"]
    priority: PriorityType | None = None


class VehicleCreate(BaseModel):
    vehicle_code: str = Field(min_length=2, max_length=40)
    driver_name: str = Field(min_length=2, max_length=80)
    vehicle_type: str = Field(default="Relief Truck", max_length=50)
    capacity_units: int = Field(default=500, ge=10)
    current_lat: float = Field(ge=-90, le=90)
    current_lng: float = Field(ge=-180, le=180)
    location_label: str = Field(default="Central Depot", max_length=120)


class VehicleUpdate(BaseModel):
    driver_name: str | None = None
    status: VehicleStatusType | None = None
    location_label: str | None = None


class HazardCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    hazard_type: Literal["Blocked Road", "Flood Zone", "Landslide", "Bridge Out"]
    severity: Literal["Medium", "High", "Critical"]
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_km: float = Field(default=3.0, gt=0.2, le=50)
    description: str = Field(default="", max_length=300)


class AllocationDecision(BaseModel):
    notes: str = Field(default="", max_length=400)


class AgentRunRequest(BaseModel):
    emergency_id: int | None = None
