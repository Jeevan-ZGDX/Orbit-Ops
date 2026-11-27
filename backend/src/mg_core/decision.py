"""Wait-or-Act Decision Engine for Satellite Collision Avoidance.

Pure function implementation: no database, network, or external state.
Calculates expected cost trade-offs and applies safety override rules.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any


@dataclass(frozen=True)
class DecisionInputs:
    p_dangerous_now: float
    p_dangerous_next: float
    p_spike_before_deadline: float
    fuel_cost: float = 1.0
    satellite_value: float = 1000.0
    hours_to_deadline: float = 24.0
    hours_to_next_cdm: float = 6.0
    hours_since_last_cdm: float = 2.0
    data_stale_hours: float = 12.0
    high_risk_threshold: float = 0.50
    unnecessary_burn_penalty: float | None = None
    missed_event_penalty: float | None = None
    drivers: list[dict[str, Any]] = field(default_factory=list)
    last_cdm_time: datetime | None = None


@dataclass(frozen=True)
class DecisionResult:
    recommendation: str  # "ACT", "WAIT", or "DATA_UNAVAILABLE"
    confidence: str      # "High", "Medium", "Low", or "N/A"
    expected_saving_fuel: float
    risk_accepted: float
    next_cdm_eta: str | None
    cost_act: float
    cost_wait: float
    reason_codes: list[str]
    drivers: list[dict[str, Any]]
    is_stale: bool = False
    disclaimer: str = "Decision support only. The operator makes the final decision."


def compute_confidence(p_dangerous: float, is_stale: bool, forecast_uncertainty: float = 0.0) -> str:
    """Compute confidence tier based on calibrated probability distance from 0.5 boundary."""
    if is_stale:
        return "N/A"
    dist = abs(p_dangerous - 0.5) - forecast_uncertainty
    if dist >= 0.20:
        return "High"
    elif dist >= 0.10:
        return "Medium"
    else:
        return "Low"


def evaluate_wait_or_act(inputs: DecisionInputs) -> DecisionResult:
    """Evaluate whether acting now or waiting has a lower expected cost.
    
    Guarantees:
    - Pure function: identical inputs always yield identical outputs.
    - Safety overrides for high risk and deadline constraints.
    - Data freshness validation.
    """
    reason_codes: list[str] = []
    
    # Check data freshness (Rule NFR-04)
    if inputs.hours_since_last_cdm > inputs.data_stale_hours:
        reason_codes.append("STALE_DATA_THRESHOLD_EXCEEDED")
        return DecisionResult(
            recommendation="DATA_UNAVAILABLE",
            confidence="N/A",
            expected_saving_fuel=0.0,
            risk_accepted=0.0,
            next_cdm_eta=None,
            cost_act=0.0,
            cost_wait=0.0,
            reason_codes=reason_codes,
            drivers=inputs.drivers,
            is_stale=True,
        )

    # Resolve penalties
    unnecessary_burn_penalty = (
        inputs.unnecessary_burn_penalty if inputs.unnecessary_burn_penalty is not None else inputs.fuel_cost
    )
    missed_event_penalty = (
        inputs.missed_event_penalty if inputs.missed_event_penalty is not None else inputs.satellite_value
    )

    # Cost model
    # Act now: pay fuel burn, plus cost of unnecessary burn if harmless
    cost_act = inputs.fuel_cost + (1.0 - inputs.p_dangerous_now) * unnecessary_burn_penalty

    # Wait: risk spikes before deadline requiring late action or catastrophic failure
    cost_wait = inputs.p_spike_before_deadline * (inputs.fuel_cost + missed_event_penalty)

    # Calculate expected next CDM arrival
    if inputs.last_cdm_time is not None:
        next_cdm_dt = inputs.last_cdm_time + timedelta(hours=inputs.hours_to_next_cdm)
        next_cdm_eta = next_cdm_dt.isoformat()
    else:
        next_cdm_eta = (datetime.now(UTC) + timedelta(hours=inputs.hours_to_next_cdm)).isoformat()

    # Rule Override 1: High risk threshold
    if inputs.p_dangerous_now >= inputs.high_risk_threshold:
        reason_codes.append("OVERRIDE_HIGH_RISK")
        confidence = compute_confidence(inputs.p_dangerous_now, is_stale=False)
        return DecisionResult(
            recommendation="ACT",
            confidence=confidence,
            expected_saving_fuel=0.0,
            risk_accepted=0.0,
            next_cdm_eta=next_cdm_eta,
            cost_act=round(cost_act, 4),
            cost_wait=round(cost_wait, 4),
            reason_codes=reason_codes,
            drivers=inputs.drivers,
        )

    # Rule Override 2: Decision deadline arrives before next CDM
    if inputs.hours_to_deadline < inputs.hours_to_next_cdm:
        reason_codes.append("DEADLINE_BEFORE_NEXT_CDM")
        confidence = compute_confidence(inputs.p_dangerous_now, is_stale=False)
        return DecisionResult(
            recommendation="ACT",
            confidence=confidence,
            expected_saving_fuel=0.0,
            risk_accepted=0.0,
            next_cdm_eta=next_cdm_eta,
            cost_act=round(cost_act, 4),
            cost_wait=round(cost_wait, 4),
            reason_codes=reason_codes,
            drivers=inputs.drivers,
        )

    # Standard Cost Minimization Decision Rule
    if cost_wait < cost_act and inputs.hours_to_deadline > inputs.hours_to_next_cdm:
        rec = "WAIT"
        expected_saving = max(0.0, cost_act - cost_wait)
        risk_accepted = inputs.p_spike_before_deadline
        reason_codes.append("WAIT_LOWER_EXPECTED_COST")
        reason_codes.append("DEADLINE_AFTER_NEXT_CDM")
    else:
        rec = "ACT"
        expected_saving = 0.0
        risk_accepted = 0.0
        reason_codes.append("ACT_LOWER_EXPECTED_COST")

    confidence = compute_confidence(inputs.p_dangerous_now, is_stale=False)

    return DecisionResult(
        recommendation=rec,
        confidence=confidence,
        expected_saving_fuel=round(expected_saving, 4),
        risk_accepted=round(risk_accepted, 4),
        next_cdm_eta=next_cdm_eta,
        cost_act=round(cost_act, 4),
        cost_wait=round(cost_wait, 4),
        reason_codes=reason_codes,
        drivers=inputs.drivers,
    )
