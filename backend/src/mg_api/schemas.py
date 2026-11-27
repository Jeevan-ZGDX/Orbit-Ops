"""Pydantic schemas for the FastAPI backend matching the data contracts."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail


class DriverContribution(BaseModel):
    feature: str
    contribution: float


class RecommendationResponse(BaseModel):
    event_id: str
    as_of: datetime
    recommendation: str  # ACT or WAIT
    confidence: str      # High, Medium, Low, N/A
    expected_saving_fuel: float
    risk_accepted: float
    next_cdm_eta: str | None = None
    drivers: list[DriverContribution] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    data_as_of: datetime
    last_cdm_at: datetime
    model_version: str
    dataset_version: str
    cost_act: float | None = None
    cost_wait: float | None = None
    disclaimer: str = "Decision support only. The operator makes the final decision."


class EventSummary(BaseModel):
    event_id: str
    mission_id: str
    object_type: str
    tca: datetime
    hours_to_tca: float
    latest_risk: float
    recommendation: str
    confidence: str
    data_freshness_hours: float
    is_stale: bool
    cdm_count: int


class EventListResponse(BaseModel):
    events: list[EventSummary]
    total: int
    cursor: str | None = None


class CDMHistoryItem(BaseModel):
    cdm_id: str
    creation_time: datetime
    time_to_tca: float
    miss_distance: float
    relative_speed: float
    risk: float
    max_risk_estimate: float | None = None


class EventHistoryResponse(BaseModel):
    event_id: str
    tca: datetime
    danger_threshold: float
    cutoff_days: float
    cdms: list[CDMHistoryItem]


class SimulateRequest(BaseModel):
    fuel_cost: float = Field(..., gt=0.0, le=100.0, description="Fuel cost per maneuver")
    satellite_value: float = Field(..., gt=0.0, le=100000.0, description="Satellite replacement value")
    high_risk_threshold: float | None = Field(0.50, ge=0.0, le=1.0)
    as_of: datetime | None = None


class OperatorActionRequest(BaseModel):
    action: str = Field(..., pattern="^(ACT|WAIT|OVERRIDE)$")
    recommendation_id: str | None = None
    expected_recommendation: str | None = None
    reason: str | None = None
    actor: str = "operator"


class OperatorActionResponse(BaseModel):
    status: str
    action_id: str
    event_id: str
    action: str
    created_at: datetime


class DecisionConfigResponse(BaseModel):
    danger_threshold: float
    cutoff_days: float
    data_stale_hours: float
    high_risk_threshold: float
    default_fuel_cost: float
    default_satellite_value: float


class AuditRecordItem(BaseModel):
    id: int
    entity: str
    entity_id: str
    event_type: str
    payload: dict[str, Any]
    prev_hash: str
    hash: str
    created_at: datetime


class AuditListResponse(BaseModel):
    records: list[AuditRecordItem]
    chain_verification: dict[str, Any]
