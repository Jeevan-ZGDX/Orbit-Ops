"""Unit tests for the pure-function Wait-or-Act Decision Engine."""

from mg_core.decision import DecisionInputs, compute_confidence, evaluate_wait_or_act


def test_standard_wait_recommendation():
    inputs = DecisionInputs(
        p_dangerous_now=0.08,
        p_dangerous_next=0.05,
        p_spike_before_deadline=0.0005,
        fuel_cost=1.0,
        satellite_value=1000.0,
        hours_to_deadline=24.0,
        hours_to_next_cdm=6.0,
        hours_since_last_cdm=2.0,
        data_stale_hours=12.0,
    )
    res = evaluate_wait_or_act(inputs)
    assert res.recommendation == "WAIT"
    assert res.expected_saving_fuel > 0
    assert res.risk_accepted == 0.0005
    assert "WAIT_LOWER_EXPECTED_COST" in res.reason_codes
    assert res.confidence == "High"


def test_override_high_risk():
    """Rule Override 1: If p_dangerous_now exceeds high_risk_threshold, recommend ACT regardless of cost."""
    inputs = DecisionInputs(
        p_dangerous_now=0.65,  # Exceeds 0.50 threshold
        p_dangerous_next=0.40,
        p_spike_before_deadline=0.001,  # even if spike is tiny
        fuel_cost=5.0,
        satellite_value=10.0,
        hours_to_deadline=30.0,
        hours_to_next_cdm=6.0,
        hours_since_last_cdm=1.0,
    )
    res = evaluate_wait_or_act(inputs)
    assert res.recommendation == "ACT"
    assert "OVERRIDE_HIGH_RISK" in res.reason_codes
    assert res.expected_saving_fuel == 0.0


def test_override_deadline_before_next_cdm():
    """Rule Override 2: If hours_to_deadline < hours_to_next_cdm, recommend ACT because no info arrives in time."""
    inputs = DecisionInputs(
        p_dangerous_now=0.05,
        p_dangerous_next=0.02,
        p_spike_before_deadline=0.01,
        fuel_cost=1.0,
        satellite_value=1000.0,
        hours_to_deadline=3.0,   # Deadline in 3 hours
        hours_to_next_cdm=6.0,   # Next CDM in 6 hours (too late)
        hours_since_last_cdm=1.0,
    )
    res = evaluate_wait_or_act(inputs)
    assert res.recommendation == "ACT"
    assert "DEADLINE_BEFORE_NEXT_CDM" in res.reason_codes


def test_stale_data_produces_data_unavailable():
    """Rule NFR-04: If data is stale, the system shall output DATA_UNAVAILABLE."""
    inputs = DecisionInputs(
        p_dangerous_now=0.05,
        p_dangerous_next=0.05,
        p_spike_before_deadline=0.01,
        hours_since_last_cdm=15.0,  # Exceeds 12.0 hours
        data_stale_hours=12.0,
    )
    res = evaluate_wait_or_act(inputs)
    assert res.recommendation == "DATA_UNAVAILABLE"
    assert res.confidence == "N/A"
    assert res.is_stale is True
    assert "STALE_DATA_THRESHOLD_EXCEEDED" in res.reason_codes


def test_confidence_tiers():
    assert compute_confidence(0.85, is_stale=False) == "High"     # |0.85 - 0.5| = 0.35 >= 0.20
    assert compute_confidence(0.10, is_stale=False) == "High"     # |0.10 - 0.5| = 0.40 >= 0.20
    assert compute_confidence(0.65, is_stale=False) == "Medium"   # |0.65 - 0.5| = 0.15
    assert compute_confidence(0.52, is_stale=False) == "Low"      # |0.52 - 0.5| = 0.02 < 0.10
    assert compute_confidence(0.50, is_stale=True) == "N/A"
